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
//   apply_patch  tool_input.command is patch text, which the engine
//                does not classify. The adapter extracts the target
//                paths (Add/Update/Delete File, Move to) and asks
//                the engine about each as an Edit, so patching a
//                credential file hits the same ask tier (-> deny).
//   mcp__*       PreToolUse passes through. PostToolUse output is
//                sent to the engine as the bare string: that is the
//                MCP shape the engine redacts, whereas wrapping it
//                as { stdout } under an mcp__ name is a shape the
//                engine deliberately leaves alone (verified against
//                the binary). Every other tool's string output is
//                wrapped as { stdout, stderr: "" } and the redacted
//                updatedToolOutput.stdout is unwrapped again.
//
// Fail-open on adapter/binary errors, matching bloodwall's Claude
// Code default -- except a bloodwall exit 2 (fail_closed malformed
// payload), which is passed through as exit 2 with its stderr, the
// hook convention for "block and show this reason".
import { spawnSync } from "node:child_process";
import path from "node:path";
import { pathToFileURL } from "node:url";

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

// Target paths from apply_patch text, in order, de-duplicated.
export function patchPaths(command) {
  const paths = [];
  for (const line of String(command || "").split("\n")) {
    const m = line.match(
      /^\*\*\* (?:Add|Update|Delete) File: (.+)$/,
    ) || line.match(/^\*\*\* Move to: (.+)$/);
    if (m) {
      const p = m[1].trim();
      if (p && !paths.includes(p)) paths.push(p);
    }
  }
  return paths;
}

function preToolUse(payload) {
  const checks = [];
  if (payload.tool_name === "apply_patch") {
    const paths = patchPaths(payload.tool_input?.command);
    for (const p of paths) {
      const filePath = path.isAbsolute(p)
        ? p
        : path.join(payload.cwd || "", p);
      checks.push(enginePayload(payload, "Edit", { file_path: filePath }));
    }
  }
  if (checks.length === 0) {
    checks.push(
      enginePayload(payload, payload.tool_name, payload.tool_input),
    );
  }
  for (const check of checks) {
    const res = runBloodwall(check);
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
    if (h && checks.length === 1) return { json: res.json }; // allow/updatedInput passthrough
  }
  return { json: {} };
}

function unwrapUpdated(updated) {
  if (typeof updated === "string") return updated;
  if (updated && typeof updated.stdout === "string") return updated.stdout;
  if (updated?.file && typeof updated.file.content === "string") {
    return updated.file.content;
  }
  if (Array.isArray(updated)) {
    const texts = updated
      .filter((b) => b && typeof b.text === "string")
      .map((b) => b.text);
    if (texts.length > 0) return texts.join("\n");
  }
  return null;
}

function postToolUse(payload) {
  const original =
    typeof payload.tool_response === "string" ? payload.tool_response : null;
  const isMcp = String(payload.tool_name || "").startsWith("mcp__");
  const engineResponse =
    original === null
      ? payload.tool_response
      : isMcp
        ? original
        : { stdout: original, stderr: "" };
  const res = runBloodwall(
    enginePayload(
      payload,
      payload.tool_name,
      payload.tool_input,
      engineResponse,
    ),
  );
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
  if (warning && original !== null) {
    // Warning only (e.g. injection flag mode): no redacted text to
    // substitute, but the warning still has to reach the model.
    return {
      json: { decision: "block", reason: `${original}\n[bloodwall] ${warning}` },
    };
  }
  return { json: {} };
}

export function handlePayload(payload) {
  if (!payload || typeof payload !== "object") return { json: {} };
  if (payload.hook_event_name === "PreToolUse") return preToolUse(payload);
  if (payload.hook_event_name === "PostToolUse") return postToolUse(payload);
  return { json: {} };
}

async function main() {
  let data = "";
  process.stdin.setEncoding("utf8");
  for await (const chunk of process.stdin) data += chunk;
  let result;
  try {
    result = handlePayload(JSON.parse(data));
  } catch {
    // Malformed payload: hand the raw bytes to the engine so a
    // fail_closed config can still block (exit 2); otherwise {}.
    const res = runBloodwall(data);
    result = res?.exit2 ? res : { json: {} };
  }
  if (result.exit2) {
    if (result.stderr) process.stderr.write(result.stderr);
    process.exit(2);
  }
  process.stdout.write(JSON.stringify(result.json ?? {}));
}

if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(process.argv[1]).href
) {
  await main();
}
