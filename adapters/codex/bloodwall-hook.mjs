#!/usr/bin/env node
// bloodwall Codex hook adapter (thin).
//
// Codex runs this as a command hook from ~/.codex/hooks.json and feeds
// it one JSON payload on stdin:
//   { session_id, turn_id, cwd, hook_event_name, model,
//     permission_mode, tool_name, tool_input, tool_response?,
//     tool_use_id }
// (captured from codex-cli 0.164.0-alpha.9 by harness.mjs; Bash
// tool_input is { command }, tool_response is a plain string).
//
// Translation to the bloodwall engine (`bloodwall hook`, the Claude
// Code-shaped contract) and back:
//   PreToolUse   deny -> permissionDecision "deny" (Codex honors it).
//                ask  -> deny too: Codex hooks have no ask/prompt
//                decision, so the ask tier blocks with an explanation
//                appended. Stricter than Claude Code, never looser.
//   PostToolUse  Codex has no updatedToolOutput, so a redacted (or
//                injection-wrapped/withheld) result is returned as
//                { decision: "block", reason: <redacted text> }.
//                The model reads the reason as the tool feedback, so
//                it sees exactly the redacted text and never the
//                original. A warning-only result (injection flag
//                mode) blocks the same way with the unchanged text
//                plus the bloodwall warning appended.
//   apply_patch  The engine checks each target path and uses the
//                original patch as the call identity for both events.
//   mcp__*       PreToolUse passes through. PostToolUse string output
//                is sent to the engine as the bare string: that is the
//                MCP shape the engine redacts, whereas wrapping it
//                as { stdout } under an mcp__ name is a shape the
//                engine deliberately leaves alone (verified against
//                the binary). Object/array MCP results
//                ({ content: [...blocks] } or a bare block array)
//                pass through as-is, and the redacted content blocks
//                are unwrapped into the block reason. Every other
//                tool's string output is wrapped as
//                { stdout, stderr: "" } and the redacted
//                updatedToolOutput.stdout is unwrapped again.
//
// Fail-open on adapter/binary errors, matching bloodwall's Claude
// Code default -- except fail_closed: a bloodwall exit 2 (malformed
// payload with no recognizable event) is passed through as exit 2
// with its stderr, and the deny/withheld JSON the engine returns
// for a malformed or unknown-event payload is translated (deny /
// block) instead of discarded, so fail_closed never passes a tool
// call or its output through unchecked.
import { spawnSync } from "node:child_process";
import { realpathSync } from "node:fs";
import { fileURLToPath } from "node:url";

const ASK_NOTE =
  " (bloodwall ask tier: Codex hooks cannot prompt for confirmation," +
  " so this is blocked instead; run it yourself if it is intended.)";

function runBloodwall(payload) {
  const bin = process.env.BLOODWALL_BIN || "bloodwall";
  const input = typeof payload === "string" ? payload : JSON.stringify(payload);
  let r;
  try {
    r = spawnSync(bin, ["hook"], {
      input,
      encoding: "utf8",
      timeout: 10000,
      maxBuffer: 70 * 1024 * 1024,
      env: process.env,
    });
  } catch {
    return null; // fail-open
  }
  if (r.error) return null; // missing binary etc: fail-open
  if (r.status === 2) return { exit2: true, stderr: r.stderr || "" };
  if (r.status !== 0 || !r.stdout || !r.stdout.trim()) return null;
  try {
    return { json: JSON.parse(r.stdout) };
  } catch {
    return null; // fail-open
  }
}

function enginePayload(payload, toolName, toolInput, toolResponse) {
  const out = {
    hook_event_name: payload.hook_event_name,
    session_id: payload.session_id || "",
    cwd: payload.cwd || "",
    tool_name: toolName,
    tool_input: toolInput || {},
  };
  if (toolResponse !== undefined) out.tool_response = toolResponse;
  return out;
}

function translatePreResult(res) {
  if (res?.exit2) return res;
  const h = res?.json?.hookSpecificOutput;
  if (h?.permissionDecision === "deny" || h?.permissionDecision === "ask") {
    const reason =
      (h.permissionDecisionReason || "bloodwall blocked this tool call") +
      (h.permissionDecision === "ask" ? ASK_NOTE : "");
    return {
      json: {
        hookSpecificOutput: {
          hookEventName: "PreToolUse",
          permissionDecision: "deny",
          permissionDecisionReason: reason,
        },
      },
    };
  }
  return { json: h ? res.json : {} };
}

function preToolUse(payload) {
  return translatePreResult(runBloodwall(
    enginePayload(payload, payload.tool_name, payload.tool_input),
  ));
}

// Text carried by one MCP content block: a text block's `text`, or
// an embedded resource block's `resource.text` (the engine redacts
// both, so dropping the latter would lose the redacted resource
// from the block reason). Binary resources (`resource.blob`) and
// resource links carry no text.
function blockText(block) {
  if (!block || typeof block !== "object") return null;
  if (typeof block.text === "string") return block.text;
  if (typeof block.resource?.text === "string") return block.resource.text;
  return null;
}

// Text of a tool result / updatedToolOutput in any shape the engine
// speaks: bare string, { stdout }, Read { file: { content } }, a
// content-block array, or the MCP object form { content: [...blocks] }.
function unwrapUpdated(updated) {
  if (typeof updated === "string") return updated;
  if (updated && typeof updated.stdout === "string") return updated.stdout;
  if (updated?.file && typeof updated.file.content === "string") {
    return updated.file.content;
  }
  if (Array.isArray(updated?.content)) return unwrapUpdated(updated.content);
  if (Array.isArray(updated)) {
    const texts = updated.map(blockText).filter((t) => t !== null);
    if (texts.length > 0) return texts.join("\n");
  }
  return blockText(updated);
}

function translatePostResult(res, original) {
  if (res?.exit2) return res;
  const h = res?.json?.hookSpecificOutput;
  if (!h) return { json: {} };
  const text = unwrapUpdated(h.updatedToolOutput);
  const warning = h.additionalContext || "";
  if (text !== null && text !== original) {
    return {
      json: {
        decision: "block",
        reason: warning ? `${text}\n[bloodwall] ${warning}` : text,
      },
    };
  }
  if (warning) {
    // Warning only (e.g. injection flag mode): no redacted text to
    // substitute, but the warning still has to reach the model. If
    // the original text could not be extracted (unknown shape),
    // block with the warning alone rather than letting the
    // unscanned original through.
    return {
      json: {
        decision: "block",
        reason: original !== null
          ? `${original}\n[bloodwall] ${warning}`
          : `[bloodwall] ${warning}`,
      },
    };
  }
  return { json: {} };
}

function postToolUse(payload) {
  const response = payload.tool_response;
  const original = unwrapUpdated(response);
  const isMcp = String(payload.tool_name || "").startsWith("mcp__");
  const engineResponse =
    typeof response !== "string"
      ? response
      : isMcp
        ? response
        : { stdout: response, stderr: "" };
  const res = runBloodwall(
    enginePayload(
      payload,
      payload.tool_name,
      payload.tool_input,
      engineResponse,
    ),
  );
  return translatePostResult(res, original);
}

// Engine verdict on a payload the adapter could not translate
// (malformed JSON, non-object, unknown event). Under fail_closed
// the engine answers exit 2, a PreToolUse deny, or a PostToolUse
// withheld output; all three must block, never pass through.
// Without fail_closed the engine stays silent and this is {}.
function translateRawResult(res) {
  if (!res) return { json: {} };
  if (res.exit2) return res;
  const h = res.json?.hookSpecificOutput;
  if (!h) return { json: {} };
  if (h.hookEventName === "PostToolUse") return translatePostResult(res, null);
  return translatePreResult(res);
}

export function handlePayload(payload, raw) {
  if (payload && typeof payload === "object" && !Array.isArray(payload)) {
    if (payload.hook_event_name === "PreToolUse") return preToolUse(payload);
    if (payload.hook_event_name === "PostToolUse") return postToolUse(payload);
  }
  // Unknown event / non-object: ask the engine with the raw bytes
  // so a fail_closed config can block instead of passing unchecked.
  return translateRawResult(runBloodwall(raw ?? JSON.stringify(payload)));
}

async function main() {
  let data = "";
  process.stdin.setEncoding("utf8");
  for await (const chunk of process.stdin) data += chunk;
  let result;
  try {
    result = handlePayload(JSON.parse(data), data);
  } catch {
    // Malformed payload: hand the raw bytes to the engine so a
    // fail_closed config can still block (exit 2, deny, or
    // withheld output); otherwise {}.
    result = translateRawResult(runBloodwall(data));
  }
  if (result.exit2) {
    if (result.stderr) process.stderr.write(result.stderr);
    process.exit(2);
  }
  process.stdout.write(JSON.stringify(result.json ?? {}));
}

function isEntrypoint() {
  try {
    return process.argv[1] &&
      realpathSync(fileURLToPath(import.meta.url)) === realpathSync(process.argv[1]);
  } catch {
    return false;
  }
}

if (isEntrypoint()) await main();
