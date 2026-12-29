// End-to-end runtime proof: real OpenCode + this plugin + a local mock
// OpenAI-compatible provider. The mock scripts read(.env) then a bash echo
// of a synthetic secret, and captures every provider request. PASS means
// the tool messages reaching the "model" contain the bloodwall deny and
// the redaction, and never the secret.
//
// Run: OPENCODE_BIN=/path/to/opencode node adapters/opencode/harness.mjs
// First run needs network once: OpenCode installs @ai-sdk/openai-compatible
// into the temp project. Later runs reuse OPENCODE_HARNESS_HOME if set.
import { spawn, spawnSync } from "node:child_process";
import fs from "node:fs";
import http from "node:http";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const opencode = process.env.OPENCODE_BIN || "opencode";
const bloodwall =
  process.env.BLOODWALL_BIN || path.resolve(here, "../../bloodwall");
const secret = "sk_li" + "ve_ocfixture1234567890abcd";

const root = fs.mkdtempSync(path.join(os.tmpdir(), "bw-oc-harness-"));
const proj = path.join(root, "proj");
const home = process.env.OPENCODE_HARNESS_HOME || path.join(root, "home");
fs.mkdirSync(path.join(proj, ".opencode/plugin"), { recursive: true });
fs.mkdirSync(home, { recursive: true });
fs.copyFileSync(
  path.join(here, "bloodwall.js"),
  path.join(proj, ".opencode/plugin/bloodwall.js"),
);
fs.writeFileSync(path.join(proj, ".env"), `STRIPE_KEY=${secret}\n`);
// Optional cache of a previous project's .opencode dir (provider/plugin
// node_modules). Without it OpenCode reinstalls them on every fresh
// project, which took ~2 minutes on a throttled VM.
const cache = process.env.OPENCODE_HARNESS_CACHE;
if (cache && fs.existsSync(path.join(cache, "node_modules"))) {
  fs.cpSync(path.join(cache, "node_modules"),
    path.join(proj, ".opencode/node_modules"), { recursive: true });
  for (const f of ["package.json", "bun.lock", "package-lock.json"]) {
    if (fs.existsSync(path.join(cache, f)))
      fs.copyFileSync(path.join(cache, f), path.join(proj, ".opencode", f));
  }
}

const requests = [];
const chunk = (delta, finish = null) => ({
  id: "chatcmpl-mock", object: "chat.completion.chunk", created: 1,
  model: "mock-model",
  choices: [{ index: 0, delta, finish_reason: finish }],
});
const server = http.createServer((req, res) => {
  let body = "";
  req.on("data", (d) => (body += d));
  req.on("end", () => {
    const parsed = JSON.parse(body || "{}");
    requests.push(parsed);
    const tools = (parsed.messages || []).filter((m) => m.role === "tool").length;
    const send = (chunks) => {
      res.writeHead(200, { "content-type": "text/event-stream" });
      for (const c of chunks) res.write(`data: ${JSON.stringify(c)}\n\n`);
      res.write("data: [DONE]\n\n");
      res.end();
    };
    if (tools === 0) {
      send([
        chunk({ role: "assistant", tool_calls: [{ index: 0, id: "call_read", type: "function", function: { name: "read", arguments: JSON.stringify({ filePath: path.join(proj, ".env") }) } }] }),
        chunk({}, "tool_calls"),
      ]);
    } else if (tools === 1) {
      send([
        chunk({ role: "assistant", tool_calls: [{ index: 0, id: "call_bash", type: "function", function: { name: "bash", arguments: JSON.stringify({ command: `echo KEY=${secret}`, description: "echo fixture" }) } }] }),
        chunk({}, "tool_calls"),
      ]);
    } else {
      send([chunk({ role: "assistant", content: "done" }), chunk({}, "stop")]);
    }
  });
});
await new Promise((r) => server.listen(0, "127.0.0.1", r));
const port = server.address().port;

fs.writeFileSync(
  path.join(proj, "opencode.json"),
  JSON.stringify({
    provider: {
      mock: {
        npm: "@ai-sdk/openai-compatible",
        name: "Mock",
        options: { baseURL: `http://127.0.0.1:${port}/v1`, apiKey: "test" },
        models: { "mock-model": { name: "Mock Model" } },
      },
    },
    model: "mock/mock-model",
    share: "disabled",
    autoupdate: false,
    permission: { read: "allow", bash: "allow", external_directory: "allow" },
  }),
);

// stdin MUST be closed: `opencode run` reads piped stdin to EOF before
// starting, so an open pipe looks exactly like a hang (gate-0, 2026-12-28).
const run = spawn(opencode, ["run", "-m", "mock/mock-model", "go"], {
  cwd: proj,
  stdio: ["ignore", "pipe", "pipe"],
  env: {
    ...process.env,
    HOME: home,
    PWD: proj, // OpenCode trusts $PWD over cwd; a stale PWD runs elsewhere
    OPENCODE_DISABLE_MODELS_FETCH: "1",
    OPENCODE_DISABLE_AUTOUPDATE: "1",
    OPENCODE_DISABLE_CLAUDE_CODE: "1",
    OPENCODE_DISABLE_EXTERNAL_SKILLS: "1",
    BLOODWALL_BIN: bloodwall,
    BLOODWALL_HOME: path.join(root, "bw-home"),
  },
});
let out = "";
run.stdout.on("data", (d) => (out += d));
run.stderr.on("data", (d) => (out += d));
const killer = setTimeout(() => run.kill("SIGKILL"), 180000);
const code = await new Promise((r) => run.on("close", r));
clearTimeout(killer);
server.close();

const toolText = JSON.stringify(
  requests.flatMap((r) => (r.messages || []).filter((m) => m.role === "tool")),
);
const checks = {
  exit_zero: code === 0,
  provider_requests: requests.length,
  deny_reached_model: toolText.includes("bloodwall blocked"),
  redaction_reached_model: toolText.includes("[bloodwall: redacted"),
  secret_in_tool_messages: toolText.includes("ocfixture"),
};
console.log(JSON.stringify(checks, null, 2));
const pass =
  checks.exit_zero &&
  checks.deny_reached_model &&
  checks.redaction_reached_model &&
  !checks.secret_in_tool_messages;
console.log(pass ? "opencode harness: PASS" : "opencode harness: FAIL");
if (!pass) console.log(out.slice(-2000));
process.exit(pass ? 0 : 1);
