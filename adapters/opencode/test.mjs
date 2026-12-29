// Unit test for the OpenCode adapter against a real bloodwall binary.
// Run: node adapters/opencode/test.mjs   (BLOODWALL_BIN overrides the path)
import assert from "node:assert";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
process.env.BLOODWALL_BIN ||=
  path.resolve(here, "../../bloodwall");
process.env.BLOODWALL_HOME =
  fs.mkdtempSync(path.join(os.tmpdir(), "bw-oc-test-"));

// Synthetic fixture assembled at runtime, never a full literal.
const secret = "sk_li" + "ve_ocfixture1234567890abcd";

const { BloodwallPlugin } = await import("./bloodwall.js");
const directory = fs.mkdtempSync(path.join(os.tmpdir(), "bw-oc-project-"));
process.on("exit", () => {
  fs.rmSync(directory, { recursive: true, force: true });
  fs.rmSync(process.env.BLOODWALL_HOME, { recursive: true, force: true });
});
const hooks = await BloodwallPlugin({ directory });
const before = hooks["tool.execute.before"];
const after = hooks["tool.execute.after"];

// PreToolUse deny: reading .env throws with the bloodwall reason.
await assert.rejects(
  before({ tool: "read", sessionID: "s" }, { args: { filePath: "/x/.env" } }),
  /bloodwall blocked reading a credential file/,
);

// Ordinary read passes.
await before(
  { tool: "read", sessionID: "s" },
  { args: { filePath: "/x/readme.md" } },
);

// Ask tier has no channel in tool.execute.before, so it blocks (documented).
await assert.rejects(
  before(
    { tool: "bash", sessionID: "s" },
    { args: { command: "rm -rf /tmp/bw-oc-ask-fixture" } },
  ),
  /bloodwall/,
);

// PostToolUse redaction mutates output before the model sees it.
const out = { output: `KEY=${secret} done`, title: "bash", metadata: {} };
await after({ tool: "bash", sessionID: "s", args: { command: "env" } }, out);
assert.ok(out.output.includes("[bloodwall: redacted stripe-secret-key]"));
assert.ok(!out.output.includes("ocfixture"));
assert.ok(out.output.includes("[bloodwall] bloodwall redacted"));

// Clean output is untouched.
const clean = { output: "build ok", title: "bash", metadata: {} };
await after({ tool: "bash", sessionID: "s", args: { command: "make" } }, clean);
assert.strictEqual(clean.output, "build ok");

// The project limit blocks the second identical call once its first result is recorded.
fs.writeFileSync(path.join(directory, ".bloodwall.toml"), "[loop]\nmax_identical_calls = 1\n");
const input = { tool: "bash", sessionID: "project", args: { command: "echo ready" } };
await before(input, { args: input.args });
await after(input, { output: "ready" });
await assert.rejects(before(input, { args: input.args }), /runaway loop/);

console.log("opencode adapter test: ok");
