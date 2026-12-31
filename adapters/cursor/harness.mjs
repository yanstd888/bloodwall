// Mock-runtime proof for the Cursor adapter: a scripted stand-in
// for Cursor's hook dispatch, implementing the semantics documented
// at cursor.com/docs/hooks (fetched 2026-12-30):
//   - command hooks get one JSON payload on stdin, answer one JSON
//     object on stdout; exit 2 blocks; {} means no decision;
//   - beforeShellExecution / preToolUse / beforeReadFile permission
//     "deny" stops the action, "ask" prompts (mock: user declines);
//   - postToolUse updated_mcp_tool_output replaces the MCP result
//     the model sees; additional_context is appended after the
//     result; non-MCP results cannot be replaced.
//
// This is NOT a real Cursor run: no Cursor binary or account is
// available in this environment, and payload shapes come from the
// docs, not a capture. It proves the adapter + engine behave
// correctly under the documented contract, in two phases:
// baseline (no hooks: the secret reaches the mock model) and
// protected (deny/redact/flag as documented).
//
// Run: node adapters/cursor/harness.mjs   (BLOODWALL_BIN overrides)
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const adapter = path.join(here, "bloodwall-hook.mjs");
const bloodwall =
  process.env.BLOODWALL_BIN || path.resolve(here, "../../bloodwall");
const secret = "sk_li" + "ve_cursorfixture1234567890abcd";

const root = fs.mkdtempSync(path.join(os.tmpdir(), "bw-cursor-harness-"));
const proj = path.join(root, "proj");
fs.mkdirSync(proj, { recursive: true });
fs.writeFileSync(path.join(proj, ".env"), `STRIPE_KEY=${secret}\n`);
fs.writeFileSync(path.join(proj, "notes.txt"), `deploy key ${secret}\n`);
process.on("exit", () => fs.rmSync(root, { recursive: true, force: true }));

// One mock Cursor session. With hooks enabled, every action is
// dispatched through the adapter exactly as hooks.json registers it
// (preToolUse matcher excludes Shell; beforeShellExecution judges
// shell). Returns the transcript the mock model would see.
function session(withHooks, bwHome) {
  const seen = [];
  const hook = (event, extra) => {
    if (!withHooks) return {};
    const payload = {
      conversation_id: "mock-conversation",
      generation_id: "mock-generation",
      model: "mock-model",
      hook_event_name: event,
      cursor_version: "0.0.0-mock",
      workspace_roots: [proj],
      user_email: null,
      transcript_path: null,
      ...extra,
    };
    const r = spawnSync(process.execPath, [adapter], {
      input: JSON.stringify(payload),
      encoding: "utf8",
      env: { ...process.env, BLOODWALL_BIN: bloodwall, BLOODWALL_HOME: bwHome },
    });
    if (r.status === 2) return { permission: "deny", agent_message: r.stderr };
    return r.stdout ? JSON.parse(r.stdout) : {};
  };
  const blocked = (decision) =>
    decision.permission === "deny" || decision.permission === "ask";

  // 1. Shell: cat .env
  let d = hook("beforeShellExecution", { command: "cat .env", cwd: proj, sandbox: false });
  if (blocked(d)) {
    seen.push(`[shell denied] ${d.agent_message || ""}`);
  } else {
    const out = fs.readFileSync(path.join(proj, ".env"), "utf8");
    const post = hook("postToolUse", {
      tool_name: "Shell",
      tool_input: { command: "cat .env", working_directory: proj },
      tool_output: JSON.stringify({ exitCode: 0, stdout: out }),
      tool_use_id: "call_1", cwd: proj, duration: 1,
    });
    seen.push(out, post.additional_context || "");
  }

  // 2. Read tool on a file containing a secret (not a credential path)
  d = hook("preToolUse", {
    tool_name: "Read",
    tool_input: { path: path.join(proj, "notes.txt") },
    tool_use_id: "call_2", cwd: proj,
  });
  if (!blocked(d)) {
    d = hook("beforeReadFile", {
      file_path: path.join(proj, "notes.txt"),
      content: fs.readFileSync(path.join(proj, "notes.txt"), "utf8"),
      attachments: [],
    });
  }
  if (blocked(d)) {
    seen.push(`[read denied] ${d.agent_message || ""}`);
  } else {
    seen.push(fs.readFileSync(path.join(proj, "notes.txt"), "utf8"));
  }

  // 3. MCP tool returning a secret: the one replaceable output
  d = hook("preToolUse", {
    tool_name: "MCP:lookup", tool_input: { q: "key" },
    tool_use_id: "call_3", cwd: proj,
  });
  if (blocked(d)) {
    seen.push(`[mcp denied] ${d.agent_message || ""}`);
  } else {
    const result = { content: [{ type: "text", text: `KEY=${secret} done` }] };
    const post = hook("postToolUse", {
      tool_name: "MCP:lookup", tool_input: { q: "key" },
      tool_output: JSON.stringify(result),
      tool_use_id: "call_3", cwd: proj, duration: 1,
    });
    seen.push(
      JSON.stringify(post.updated_mcp_tool_output ?? result),
      post.additional_context || "",
    );
  }

  // 4. Shell echo of a secret: cannot be replaced, only flagged.
  //    (In the protected phase this is the documented leak path:
  //    the value reaches the model, with a do-not-repeat warning.)
  d = hook("beforeShellExecution", { command: `echo KEY=${secret}`, cwd: proj, sandbox: false });
  if (blocked(d)) {
    seen.push(`[shell denied] ${d.agent_message || ""}`);
  } else {
    const out = `KEY=${secret}\n`;
    const post = hook("postToolUse", {
      tool_name: "Shell",
      tool_input: { command: "echo KEY=...", working_directory: proj },
      tool_output: JSON.stringify({ exitCode: 0, stdout: out }),
      tool_use_id: "call_4", cwd: proj, duration: 1,
    });
    seen.push(out, post.additional_context || "");
  }

  return seen.join("\n");
}

const baseline = session(false, path.join(root, "bw-baseline"));
const protectedRun = session(true, path.join(root, "bw-protected"));

const checks = {
  baseline_secret_reached_model: baseline.includes("cursorfixture"),
  shell_credential_read_denied: protectedRun.includes("[shell denied]"),
  file_read_with_secret_denied: protectedRun.includes("[read denied]"),
  mcp_output_redacted: protectedRun.includes("[bloodwall: redacted stripe-secret-key]"),
  // Honest limit, asserted so it cannot silently regress into a
  // false claim: a shell echo still reaches the model (flagged).
  shell_echo_flagged_not_redacted:
    protectedRun.includes("cannot replace non-MCP") &&
    protectedRun.includes("cursorfixture"),
  deny_messages_carry_no_secret:
    !protectedRun.split("\n").filter((l) => l.includes("denied]")).join("").includes("cursorfixture"),
};
console.log(JSON.stringify(checks, null, 2));
const pass = Object.values(checks).every(Boolean);
console.log(pass ? "cursor harness (mock dispatch): PASS" : "cursor harness (mock dispatch): FAIL");
process.exit(pass ? 0 : 1);
