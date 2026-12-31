// bloodwall OpenCode plugin (thin adapter).
// Shells out to `bloodwall hook` with a Claude Code-shaped payload:
//   tool.execute.before -> PreToolUse  (throw on deny; ask -> throw too,
//                                        OpenCode has no ask channel here)
//   tool.execute.after  -> PostToolUse (apply updatedToolOutput + warning)
// Fail-open on adapter/binary errors, matching bloodwall's Claude
// default -- unless fail_closed is set in the user config
// (~/.bloodwall/config.toml, BLOODWALL_HOME overrides) or the
// project .bloodwall.toml (project may only tighten, so either
// file saying true wins). Under fail_closed an engine error,
// a non-zero exit (exit 2 is the engine's own fail_closed
// block), or unparseable engine output blocks the tool call
// before it runs and withholds tool output after it ran,
// instead of silently passing unchecked.
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const BIN = process.env.BLOODWALL_BIN || "bloodwall";
const TOOL_MAP = {
  read: "Read", bash: "Bash", edit: "Edit", write: "Write",
  grep: "Grep", glob: "Glob", webfetch: "WebFetch", websearch: "WebSearch",
  list: "Glob", patch: "Edit",
};

function mapArgs(tool, args) {
  const a = { ...(args || {}) };
  if (a.filePath && !a.file_path) a.file_path = a.filePath;
  if (a.filepath && !a.file_path) a.file_path = a.filepath;
  return a;
}

function configSaysFailClosed(file) {
  try {
    const text = fs.readFileSync(file, "utf8");
    for (const raw of text.split("\n")) {
      const line = raw.split("#")[0].trim();
      if (/^fail_closed\s*=\s*true$/.test(line)) return true;
    }
  } catch {
    // missing/unreadable config: not a fail_closed signal here;
    // the engine itself still decides when it can run.
  }
  return false;
}

export function failClosed(directory) {
  const home = process.env.BLOODWALL_HOME ||
    path.join(os.homedir(), ".bloodwall");
  if (configSaysFailClosed(path.join(home, "config.toml"))) return true;
  if (directory &&
      configSaysFailClosed(path.join(directory, ".bloodwall.toml"))) {
    return true;
  }
  return false;
}

// { res } on a usable engine answer (res null = engine had
// nothing to say, the allow shape); { error } when the engine
// could not be run or its answer could not be trusted.
function runHook(payload) {
  try {
    const r = spawnSync(BIN, ["hook"], {
      input: JSON.stringify(payload),
      encoding: "utf8",
      timeout: 10000,
      env: process.env,
    });
    if (r.error) return { error: `bloodwall binary error: ${r.error.message}` };
    if (r.status !== 0) {
      return { error: `bloodwall hook exited ${r.status}${r.stderr ? `: ${r.stderr.trim()}` : ""}` };
    }
    if (!r.stdout || !r.stdout.trim()) return { res: null };
    return { res: JSON.parse(r.stdout) };
  } catch (e) {
    return { error: `bloodwall hook output unusable: ${e.message}` };
  }
}

export const BloodwallPlugin = async ({ directory }) => ({
  "tool.execute.before": async (input, output) => {
    const tool = TOOL_MAP[input.tool] || input.tool;
    const { res, error } = runHook({
      hook_event_name: "PreToolUse",
      session_id: input.sessionID || "",
      cwd: directory,
      tool_name: tool,
      tool_input: mapArgs(input.tool, output.args),
    });
    if (error) {
      if (failClosed(directory)) {
        throw new Error(
          `bloodwall fail_closed: tool call blocked because the guard could not run (${error}). Fix the bloodwall install or set fail_closed = false in ~/.bloodwall/config.toml.`);
      }
      return; // fail-open default
    }
    const h = res?.hookSpecificOutput;
    if (h?.permissionDecision === "deny" || h?.permissionDecision === "ask") {
      throw new Error(h.permissionDecisionReason || "bloodwall blocked this tool call");
    }
    if (h?.updatedInput && typeof h.updatedInput === "object") {
      Object.assign(output.args, h.updatedInput);
    }
  },
  "tool.execute.after": async (input, output) => {
    const tool = TOOL_MAP[input.tool] || input.tool;
    const original = typeof output.output === "string" ? output.output : "";
    const { res, error } = runHook({
      hook_event_name: "PostToolUse",
      session_id: input.sessionID || "",
      cwd: directory,
      tool_name: tool,
      tool_input: mapArgs(input.tool, input.args),
      tool_response: tool === "Read"
        ? { type: "text", file: { filePath: mapArgs(input.tool, input.args).file_path || "", content: original } }
        : { stdout: original, stderr: "" },
    });
    if (error) {
      if (failClosed(directory)) {
        output.output =
          "[bloodwall: tool output withheld (fail_closed)]\n" +
          `[bloodwall] fail_closed: tool output withheld because the guard could not run (${error}).`;
      }
      return; // fail-open default: output untouched
    }
    const h = res?.hookSpecificOutput;
    if (!h) return;
    const updated = h.updatedToolOutput;
    let text = null;
    if (typeof updated === "string") text = updated;
    else if (updated && typeof updated.stdout === "string") text = updated.stdout;
    else if (updated?.file && typeof updated.file.content === "string") text = updated.file.content;
    if (text !== null) output.output = text;
    if (h.additionalContext) {
      output.output = `${output.output}\n[bloodwall] ${h.additionalContext}`;
    }
  },
});
export default BloodwallPlugin;
