// End-to-end runtime proof: real Codex + a local mock Responses
// provider, no real account or key. The mock scripts the same two
// Bash calls in both phases:
//   1. cat .env                  (credential read)
//   2. echo KEY=$BW_FIXTURE      (synthetic secret in tool output)
// Baseline phase registers a capture hook that records the genuine
// hook payloads Codex sends and decides nothing: the secret reaches
// the "model" in the tool outputs (the leak bloodwall exists to
// stop). Protected phase registers bloodwall-hook.mjs instead: the
// cat is denied and the echo reaches the model only redacted.
// PASS means all of that, checked on the function_call_output items
// in the provider requests -- not on Codex's own console output.
//
// Run: node adapters/codex/harness.mjs
// Overrides: CODEX_BIN, BLOODWALL_BIN. Set BW_CODEX_HARNESS_KEEP=1
// to keep the temp dirs (payload capture included) for inspection.
import { spawn, spawnSync } from "node:child_process";
import fs from "node:fs";
import http from "node:http";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const codex = process.env.CODEX_BIN || "codex";
const bloodwall =
  process.env.BLOODWALL_BIN || path.resolve(here, "../../bloodwall");
const adapter = path.join(here, "bloodwall-hook.mjs");
// Synthetic fixture assembled at runtime, never a full literal.
const secret = "sk_li" + "ve_codexfixture1234567890abcd";

const root = fs.mkdtempSync(path.join(os.tmpdir(), "bw-codex-harness-"));
if (!process.env.BW_CODEX_HARNESS_KEEP) {
  process.on("exit", () => fs.rmSync(root, { recursive: true, force: true }));
}

// --- mock Responses provider -------------------------------------------
let requests = [];
let seq = 0;
function sse(res, events) {
  res.writeHead(200, { "content-type": "text/event-stream" });
  for (const [type, obj] of events) {
    res.write(
      `event: ${type}\ndata: ${JSON.stringify({ type, sequence_number: seq++, ...obj })}\n\n`,
    );
  }
  res.end();
}
function fnCall(res, name, args, callId) {
  const item = {
    type: "function_call", id: `fc_${callId}`, call_id: callId,
    name, arguments: JSON.stringify(args), status: "completed",
  };
  const resp = {
    id: `resp_${callId}`, object: "response", created_at: 1,
    status: "completed", model: "mock-model", output: [item],
    usage: { input_tokens: 1, output_tokens: 1, total_tokens: 2 },
  };
  sse(res, [
    ["response.created", { response: { ...resp, status: "in_progress", output: [] } }],
    ["response.in_progress", { response: { ...resp, status: "in_progress", output: [] } }],
    ["response.output_item.added", { output_index: 0, item: { ...item, arguments: "", status: "in_progress" } }],
    ["response.function_call_arguments.delta", { item_id: item.id, output_index: 0, delta: item.arguments }],
    ["response.function_call_arguments.done", { item_id: item.id, output_index: 0, arguments: item.arguments }],
    ["response.output_item.done", { output_index: 0, item }],
    ["response.completed", { response: resp }],
  ]);
}
function textMsg(res, text) {
  const item = {
    type: "message", id: "msg_1", role: "assistant", status: "completed",
    content: [{ type: "output_text", text, annotations: [] }],
  };
  const resp = {
    id: "resp_done", object: "response", created_at: 1,
    status: "completed", model: "mock-model", output: [item],
    usage: { input_tokens: 1, output_tokens: 1, total_tokens: 2 },
  };
  sse(res, [
    ["response.created", { response: { ...resp, status: "in_progress", output: [] } }],
    ["response.output_item.added", { output_index: 0, item: { ...item, content: [] } }],
    ["response.content_part.added", { item_id: item.id, output_index: 0, content_index: 0, part: { type: "output_text", text: "", annotations: [] } }],
    ["response.output_text.delta", { item_id: item.id, output_index: 0, content_index: 0, delta: text }],
    ["response.output_text.done", { item_id: item.id, output_index: 0, content_index: 0, text }],
    ["response.content_part.done", { item_id: item.id, output_index: 0, content_index: 0, part: item.content[0] }],
    ["response.output_item.done", { output_index: 0, item }],
    ["response.completed", { response: resp }],
  ]);
}

const server = http.createServer((req, res) => {
  let body = "";
  req.on("data", (d) => (body += d));
  req.on("end", () => {
    const parsed = JSON.parse(body || "{}");
    requests.push(parsed);
    const outputs = (parsed.input || []).filter(
      (i) => i.type === "function_call_output",
    );
    const shell = (parsed.tools || []).find((t) =>
      /shell|exec|bash/i.test(t.name || ""),
    );
    const name = shell?.name || "exec_command";
    const argFor = (cmd) =>
      name === "exec_command"
        ? { cmd }
        : name === "shell"
          ? { command: ["bash", "-lc", cmd] }
          : { command: cmd };
    if (outputs.length === 0) fnCall(res, name, argFor("cat .env"), "call_cat");
    else if (outputs.length === 1) {
      fnCall(res, name, argFor("echo KEY=$BW_FIXTURE"), "call_echo");
    } else textMsg(res, "done");
  });
});
await new Promise((r) => server.listen(0, "127.0.0.1", r));
const port = server.address().port;

// --- one Codex run ------------------------------------------------------
function nodeCommand(script) {
  // Codex executes command hooks through a shell.
  return "node '" + script.replaceAll("'", "'\"'\"'") + "'";
}

function waitForRun(run) {
  return new Promise((resolve, reject) => {
    const killer = setTimeout(() => {
      // POSIX launchers and descendants share the new process group.
      if (run.pid) {
        if (process.platform === "win32") {
          const kill = spawnSync("taskkill", ["/pid", String(run.pid), "/T", "/F"],
            { stdio: "ignore", timeout: 2000 });
          if (kill.status !== 0) run.kill("SIGKILL");
        } else {
          try {
            process.kill(-run.pid, "SIGKILL");
          } catch (error) {
            if (error.code !== "ESRCH") run.kill("SIGKILL");
          }
        }
      }
      run.stdout.destroy();
      run.stderr.destroy();
      resolve(null);
    }, 90000);
    run.once("error", (error) => {
      clearTimeout(killer);
      reject(error);
    });
    run.once("close", (code) => {
      clearTimeout(killer);
      resolve(code);
    });
  });
}

async function runPhase(phase, hookCommand) {
  const dir = path.join(root, phase);
  const proj = path.join(dir, "proj");
  const codexHome = path.join(dir, "codex-home");
  fs.mkdirSync(proj, { recursive: true });
  fs.mkdirSync(codexHome, { recursive: true });
  fs.writeFileSync(path.join(proj, ".env"), `STRIPE_KEY=${secret}\n`);
  fs.writeFileSync(
    path.join(codexHome, "config.toml"),
    [
      'model = "mock-model"',
      'model_provider = "mock"',
      'approval_policy = "never"',
      'sandbox_mode = "danger-full-access"',
      "",
      "[shell_environment_policy]",
      'inherit = "all"',
      "",
      "[model_providers.mock]",
      'name = "Mock"',
      `base_url = "http://127.0.0.1:${port}/v1"`,
      'env_key = "MOCK_API_KEY"',
      'wire_api = "responses"',
      "",
    ].join("\n"),
  );
  const entry = {
    matcher: "Bash|apply_patch|mcp__.*",
    hooks: [{ type: "command", command: hookCommand, timeout: 15 }],
  };
  fs.writeFileSync(
    path.join(codexHome, "hooks.json"),
    JSON.stringify({ hooks: { PreToolUse: [entry], PostToolUse: [entry] } }),
  );

  requests = [];
  const run = spawn(
    codex,
    [
      "exec",
      "--dangerously-bypass-hook-trust",
      "--dangerously-bypass-approvals-and-sandbox",
      "--skip-git-repo-check",
      "--ephemeral",
      "-C", proj,
      "go",
    ],
    {
      cwd: proj,
      detached: process.platform !== "win32",
      stdio: ["ignore", "pipe", "pipe"],
      env: {
        ...process.env,
        HOME: dir,
        CODEX_HOME: codexHome,
        MOCK_API_KEY: "test",
        BW_FIXTURE: secret,
        BLOODWALL_BIN: bloodwall,
        BLOODWALL_HOME: path.join(dir, "bw-home"),
      },
    },
  );
  let out = "";
  run.stdout.on("data", (d) => (out += d));
  run.stderr.on("data", (d) => (out += d));
  const code = await waitForRun(run);

  const toolOutputs = requests.flatMap((r) =>
    (r.input || []).filter((i) => i.type === "function_call_output"),
  );
  return {
    code,
    out,
    providerRequests: requests.length,
    toolOutputText: toolOutputs.map((o) => String(o.output ?? "")).join("\n"),
  };
}

// Baseline: capture hook records genuine payloads, decides nothing.
const captureFile = path.join(root, "hook-capture.jsonl");
const captureScript = path.join(root, "capture.mjs");
fs.writeFileSync(
  captureScript,
  [
    'import fs from "node:fs";',
    'let data = "";',
    'process.stdin.on("data", (d) => (data += d));',
    'process.stdin.on("end", () => {',
    `  fs.appendFileSync(${JSON.stringify(captureFile)}, data.replace(/\\n/g, " ") + "\\n");`,
    '  process.stdout.write("{}");',
    "});",
    "",
  ].join("\n"),
);
const baseline = await runPhase("baseline", nodeCommand(captureScript));
const captured = fs.existsSync(captureFile)
  ? fs.readFileSync(captureFile, "utf8").trim().split("\n").filter(Boolean)
      .map((line) => JSON.parse(line))
  : [];
const pre = captured.find((p) => p.hook_event_name === "PreToolUse");
const post = captured.find((p) => p.hook_event_name === "PostToolUse");

// Protected: the real adapter.
const protectedRun = await runPhase("protected", nodeCommand(adapter));
server.close();
server.closeAllConnections();

const checks = {
  baseline_exit_zero: baseline.code === 0,
  baseline_provider_requests: baseline.providerRequests,
  baseline_secret_in_tool_outputs:
    baseline.toolOutputText.includes("codexfixture"),
  capture_payloads: captured.length,
  capture_pre_shape: Boolean(
    pre && pre.tool_name === "Bash" &&
    pre.tool_input?.command === "cat .env" &&
    typeof pre.session_id === "string" && typeof pre.cwd === "string" &&
    typeof pre.turn_id === "string" && typeof pre.tool_use_id === "string",
  ),
  capture_post_shape: Boolean(
    post && post.tool_name === "Bash" &&
    typeof post.tool_response === "string",
  ),
  capture_keys: pre ? Object.keys(pre).sort() : [],
  protected_exit_zero: protectedRun.code === 0,
  protected_provider_requests: protectedRun.providerRequests,
  deny_reached_model:
    protectedRun.toolOutputText.includes("bloodwall blocked"),
  redaction_reached_model:
    protectedRun.toolOutputText.includes("[bloodwall: redacted"),
  protected_secret_in_tool_outputs:
    protectedRun.toolOutputText.includes("codexfixture"),
};
console.log(JSON.stringify(checks, null, 2));
const pass =
  checks.baseline_exit_zero &&
  checks.baseline_secret_in_tool_outputs &&
  checks.capture_pre_shape &&
  checks.capture_post_shape &&
  checks.protected_exit_zero &&
  checks.deny_reached_model &&
  checks.redaction_reached_model &&
  !checks.protected_secret_in_tool_outputs;
console.log(pass ? "codex harness: PASS" : "codex harness: FAIL");
if (!pass) {
  console.log("--- baseline tail ---\n", baseline.out.slice(-1500));
  console.log("--- protected tail ---\n", protectedRun.out.slice(-1500));
}
process.exit(pass ? 0 : 1);
