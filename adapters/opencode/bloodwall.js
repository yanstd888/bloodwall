// bloodwall OpenCode plugin (thin adapter).
// Shells out to `bloodwall hook` with a Claude Code-shaped payload:
//   tool.execute.before -> PreToolUse  (throw on deny; ask -> throw too,
//                                        OpenCode has no ask channel here)
//   tool.execute.after  -> PostToolUse (apply updatedToolOutput + warning)
// Fail-open on adapter/binary errors, matching bloodwall's Claude default.
import { spawnSync } from "node:child_process";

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

function runHook(payload) {
  try {
    const r = spawnSync(BIN, ["hook"], {
      input: JSON.stringify(payload),
      encoding: "utf8",
      timeout: 10000,
      env: process.env,
    });
    if (r.error || r.status !== 0 || !r.stdout) return null;
    return JSON.parse(r.stdout);
  } catch {
    return null; // fail-open
  }
}

export const BloodwallPlugin = async ({ directory }) => ({
  "tool.execute.before": async (input, output) => {
    const tool = TOOL_MAP[input.tool] || input.tool;
    const res = runHook({
      hook_event_name: "PreToolUse",
      session_id: input.sessionID || "",
      cwd: directory,
      tool_name: tool,
      tool_input: mapArgs(input.tool, output.args),
    });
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
    const res = runHook({
      hook_event_name: "PostToolUse",
      session_id: input.sessionID || "",
      cwd: directory,
      tool_name: tool,
      tool_input: mapArgs(input.tool, input.args),
      tool_response: tool === "Read"
        ? { type: "text", file: { filePath: mapArgs(input.tool, input.args).file_path || "", content: original } }
        : { stdout: original, stderr: "" },
    });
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
