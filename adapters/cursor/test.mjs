// Unit test for the Cursor adapter against a real bloodwall binary.
// Drives bloodwall-hook.mjs as a subprocess, exactly as Cursor does:
// one JSON payload on stdin, one JSON object on stdout. Payload
// shapes are from the official Cursor hooks docs (cursor.com/docs/
// hooks, fetched 2026-12-30), not captured from a real Cursor run.
// Run: node adapters/cursor/test.mjs   (BLOODWALL_BIN overrides)
import assert from "node:assert";
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const adapter = path.join(here, "bloodwall-hook.mjs");
const bloodwall =
  process.env.BLOODWALL_BIN || path.resolve(here, "../../bloodwall");
const bwHome = fs.mkdtempSync(path.join(os.tmpdir(), "bw-cursor-test-"));
const proj = fs.mkdtempSync(path.join(os.tmpdir(), "bw-cursor-proj-"));
process.on("exit", () => {
  fs.rmSync(bwHome, { recursive: true, force: true });
  fs.rmSync(proj, { recursive: true, force: true });
});

// Synthetic fixture assembled at runtime, never a full literal.
const secret = "sk_li" + "ve_cursorfixture1234567890abcd";

function payload(event, extra) {
  return {
    conversation_id: "test-conversation",
    generation_id: "test-generation",
    model: "mock-model",
    hook_event_name: event,
    cursor_version: "0.0.0-test",
    workspace_roots: [proj],
    user_email: null,
    transcript_path: null,
    ...extra,
  };
}

function run(input, env = {}) {
  const r = spawnSync(process.execPath, [adapter], {
    input: typeof input === "string" ? input : JSON.stringify(input),
    encoding: "utf8",
    env: {
      ...process.env,
      BLOODWALL_BIN: bloodwall,
      BLOODWALL_HOME: bwHome,
      ...env,
    },
  });
  return {
    status: r.status,
    stderr: r.stderr,
    json: r.stdout ? JSON.parse(r.stdout) : null,
  };
}

// beforeShellExecution deny: cat .env is refused before it runs.
let r = run(payload("beforeShellExecution", { command: "cat .env", cwd: proj, sandbox: false }));
assert.strictEqual(r.status, 0);
assert.strictEqual(r.json.permission, "deny");
assert.match(r.json.agent_message, /bloodwall blocked/);

// Ordinary shell command passes with no permission decision, so
// Cursor's own approval flow is never overridden by an "allow".
r = run(payload("beforeShellExecution", { command: "echo hi", cwd: proj, sandbox: false }));
assert.deepStrictEqual(r.json, {});

// Ask tier keeps its prompt on beforeShellExecution (enforced there).
r = run(payload("beforeShellExecution", { command: "rm -rf /tmp/bw-cursor-ask-fixture", cwd: proj, sandbox: false }));
assert.strictEqual(r.json.permission, "ask");
assert.match(r.json.user_message, /recursive delete/);

// preToolUse Read: credential file denied, via both documented-ish
// input keys. { path } alone is not denied by the engine, so this
// also proves the adapter's alias mapping.
for (const input of [{ file_path: path.join(proj, ".env") }, { path: path.join(proj, ".env") }]) {
  r = run(payload("preToolUse", { tool_name: "Read", tool_input: input, tool_use_id: "call_1", cwd: proj }));
  assert.strictEqual(r.json.permission, "deny");
  assert.match(r.json.agent_message, /credential file/);
}

// preToolUse Write to a credential file: engine ask tier becomes
// deny (preToolUse ask is documented as not enforced), with note.
r = run(payload("preToolUse", { tool_name: "Write", tool_input: { file_path: path.join(proj, ".env"), content: "X=1" }, tool_use_id: "call_2", cwd: proj }));
assert.strictEqual(r.json.permission, "deny");
assert.match(r.json.agent_message, /ask tier/);

// Ordinary preToolUse passes; MCP pre-tool passes under its name.
r = run(payload("preToolUse", { tool_name: "Read", tool_input: { path: path.join(proj, "README.md") }, tool_use_id: "call_3", cwd: proj }));
assert.deepStrictEqual(r.json, {});
r = run(payload("preToolUse", { tool_name: "MCP:lookup", tool_input: { q: "x" }, tool_use_id: "call_4", cwd: proj }));
assert.deepStrictEqual(r.json, {});

// beforeReadFile: credential path denied even with clean content.
r = run(payload("beforeReadFile", { file_path: path.join(proj, ".env"), content: "X=1\n", attachments: [] }));
assert.strictEqual(r.json.permission, "deny");

// beforeReadFile: ordinary file whose contents contain a secret is
// denied (Cursor cannot redact a read), and the secret never
// appears in the adapter's output.
r = run(payload("beforeReadFile", { file_path: path.join(proj, "notes.txt"), content: `KEY=${secret}\n`, attachments: [] }));
assert.strictEqual(r.json.permission, "deny");
assert.match(r.json.agent_message, /cannot redact/);
assert.ok(!JSON.stringify(r.json).includes("cursorfixture"));

// beforeReadFile / beforeTabFileRead: clean file passes.
for (const event of ["beforeReadFile", "beforeTabFileRead"]) {
  r = run(payload(event, { file_path: path.join(proj, "notes.txt"), content: "hello\n", attachments: [] }));
  assert.deepStrictEqual(r.json, {});
}

// postToolUse MCP: redacted result replaces what the model sees.
r = run(payload("postToolUse", {
  tool_name: "MCP:lookup",
  tool_input: { q: "x" },
  tool_output: JSON.stringify({ content: [{ type: "text", text: `KEY=${secret} done` }] }),
  tool_use_id: "call_5",
  cwd: proj,
  duration: 12,
}));
assert.ok(JSON.stringify(r.json.updated_mcp_tool_output).includes("[bloodwall: redacted stripe-secret-key]"));
assert.ok(!JSON.stringify(r.json).includes("cursorfixture"));

// postToolUse MCP with a bare-string result wraps into content blocks.
r = run(payload("postToolUse", {
  tool_name: "MCP:lookup",
  tool_input: { q: "x" },
  tool_output: JSON.stringify(`KEY=${secret} done`),
  tool_use_id: "call_6",
  cwd: proj,
  duration: 12,
}));
assert.ok(JSON.stringify(r.json.updated_mcp_tool_output).includes("[bloodwall: redacted stripe-secret-key]"));
assert.ok(!JSON.stringify(r.json).includes("cursorfixture"));

// postToolUse Shell: no replacement field exists, so the adapter
// flags honestly via additional_context and never echoes the secret
// or claims it was kept from the model.
r = run(payload("postToolUse", {
  tool_name: "Shell",
  tool_input: { command: "env", working_directory: proj },
  tool_output: JSON.stringify({ exitCode: 0, stdout: `KEY=${secret} done\n` }),
  tool_use_id: "call_7",
  cwd: proj,
  duration: 12,
}));
assert.strictEqual(r.json.updated_mcp_tool_output, undefined);
assert.match(r.json.additional_context, /cannot replace non-MCP/);
assert.match(r.json.additional_context, /stripe-secret-key/);
assert.ok(!JSON.stringify(r.json).includes("cursorfixture"));

// postToolUse clean output: no warning, no replacement.
r = run(payload("postToolUse", {
  tool_name: "Shell",
  tool_input: { command: "echo hi", working_directory: proj },
  tool_output: JSON.stringify({ exitCode: 0, stdout: "hi\n" }),
  tool_use_id: "call_8",
  cwd: proj,
  duration: 12,
}));
assert.deepStrictEqual(r.json, {});

// Unknown/unregistered event: observe only.
r = run(payload("afterShellExecution", { command: "echo hi", output: "hi\n", duration: 1, sandbox: false }));
assert.deepStrictEqual(r.json, {});

// Malformed stdin fails open by default; missing binary fails open.
r = run("not json");
assert.strictEqual(r.status, 0);
assert.deepStrictEqual(r.json, {});
r = run(payload("beforeShellExecution", { command: "cat .env", cwd: proj, sandbox: false }), { BLOODWALL_BIN: "/nonexistent/bloodwall" });
assert.deepStrictEqual(r.json, {});

console.log("cursor adapter test: PASS");
