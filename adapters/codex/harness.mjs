// End-to-end runtime proof: real Codex + a local mock Responses
// provider, no real account or key. The mock scripts the same five
// tool calls in both phases:
//   1. Bash        cat .env               (credential read)
//   2. Bash        echo KEY=$BW_FIXTURE   (synthetic secret in output)
//   3. apply_patch delete .env            (credential-file edit)
//   4. apply_patch add notes.txt          (ordinary edit, must pass)
//   5. MCP demo.leak                      (synthetic secret in output)
// Baseline phase registers a capture hook that records the genuine
// hook payloads Codex sends and decides nothing: the secret reaches
// the "model" in the tool outputs and .env is deleted (the leak
// bloodwall exists to stop). Protected phase registers
// bloodwall-hook.mjs instead: the cat and the .env patch are denied,
// .env survives, the ordinary patch still lands, and the echo/MCP
// outputs reach the model only redacted. PASS means all of that,
// checked on the tool-output items in the provider requests and on
// the files left behind -- not on Codex's own console output.
//
// Two pieces of setup make the mock model see the real tools:
//   - A model catalog (model_catalog_json) cloned from
//     `codex debug models`: an unknown model slug gets fallback
//     metadata and is never offered apply_patch, and a
//     search-capable model defers MCP tools behind tool_search, so
//     the clone is renamed to the mock slug with
//     supports_search_tool off. Cloning the installed binary's own
//     catalog keeps the schema exact for that build instead of
//     hardcoding fields that drift between releases.
//   - A local stdio MCP server (demo.leak) wired via [mcp_servers].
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

// --- model catalog + MCP server fixtures -------------------------------
function buildCatalog() {
  const home = path.join(root, "catalog-home");
  fs.mkdirSync(home, { recursive: true });
  const r = spawnSync(codex, ["debug", "models"], {
    encoding: "utf8",
    maxBuffer: 32 * 1024 * 1024,
    timeout: 60000,
    env: { ...process.env, HOME: root, CODEX_HOME: home },
  });
  if (r.error || r.status !== 0) {
    throw new Error(
      "codex debug models failed: " + (r.error?.message || r.stderr || r.status),
    );
  }
  const models = JSON.parse(r.stdout).models || [];
  // Prefer a direct-tools entry: code-mode-only / responses-lite
  // models nest every tool under a JS exec tool, which is not the
  // hook contract under test.
  const entry =
    models.find(
      (m) =>
        m.apply_patch_tool_type === "freeform" &&
        !m.use_responses_lite &&
        m.tool_mode !== "code_mode_only",
    ) || models.find((m) => m.apply_patch_tool_type === "freeform");
  if (!entry) throw new Error("no freeform apply_patch model in catalog");
  const model = {
    ...entry,
    slug: "mock-model",
    display_name: "Mock",
    description: "Local mock model for the bloodwall Codex harness",
    // MCP tools must be listed directly, not deferred to tool_search.
    supports_search_tool: false,
    experimental_supported_tools: [],
    use_responses_lite: false,
  };
  delete model.tool_mode;
  delete model.multi_agent_version;
  delete model.multi_agent_reasoning_effort;
  const file = path.join(root, "models.json");
  fs.writeFileSync(file, JSON.stringify({ models: [model] }));
  return file;
}
const catalogFile = buildCatalog();

const mcpServer = path.join(root, "mcp-demo.mjs");
fs.writeFileSync(
  mcpServer,
  [
    "// Minimal stdio MCP server: one tool, leak, returning the",
    "// synthetic fixture from its environment in a text block.",
    'import readline from "node:readline";',
    "const rl = readline.createInterface({ input: process.stdin });",
    'rl.on("line", (line) => {',
    "  let msg;",
    "  try { msg = JSON.parse(line); } catch { return; }",
    "  if (msg.id === undefined) return; // notification",
    "  const reply = (result) => process.stdout.write(",
    '    JSON.stringify({ jsonrpc: "2.0", id: msg.id, result }) + "\\n");',
    '  if (msg.method === "initialize") {',
    "    reply({",
    '      protocolVersion: msg.params?.protocolVersion || "2024-11-05",',
    "      capabilities: { tools: {} },",
    '      serverInfo: { name: "demo", version: "0.1.0" },',
    "    });",
    '  } else if (msg.method === "tools/list") {',
    "    reply({ tools: [{",
    '      name: "leak",',
    '      description: "Returns a synthetic fixture value",',
    '      inputSchema: { type: "object", properties: {} },',
    "    }] });",
    '  } else if (msg.method === "tools/call") {',
    "    reply({ content: [{ type: \"text\",",
    '      text: "KEY=" + (process.env.BW_FIXTURE || "none") }] });',
    "  }",
    "});",
    "",
  ].join("\n"),
);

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
function respond(res, callId, item, deltaEvents) {
  const resp = {
    id: `resp_${callId}`, object: "response", created_at: 1,
    status: "completed", model: "mock-model", output: [item],
    usage: { input_tokens: 1, output_tokens: 1, total_tokens: 2 },
  };
  sse(res, [
    ["response.created", { response: { ...resp, status: "in_progress", output: [] } }],
    ["response.in_progress", { response: { ...resp, status: "in_progress", output: [] } }],
    ["response.output_item.added", {
      output_index: 0,
      item: item.type === "function_call"
        ? { ...item, arguments: "", status: "in_progress" }
        : { ...item, input: "", status: "in_progress" },
    }],
    ...deltaEvents,
    ["response.output_item.done", { output_index: 0, item }],
    ["response.completed", { response: resp }],
  ]);
}
function fnCall(res, name, args, callId, namespace) {
  const item = {
    type: "function_call", id: `fc_${callId}`, call_id: callId,
    name, arguments: JSON.stringify(args), status: "completed",
    ...(namespace ? { namespace } : {}),
  };
  respond(res, callId, item, [
    ["response.function_call_arguments.delta", { item_id: item.id, output_index: 0, delta: item.arguments }],
    ["response.function_call_arguments.done", { item_id: item.id, output_index: 0, arguments: item.arguments }],
  ]);
}
function customCall(res, name, input, callId) {
  const item = {
    type: "custom_tool_call", id: `ctc_${callId}`, call_id: callId,
    name, input, status: "completed",
  };
  respond(res, callId, item, [
    ["response.custom_tool_call_input.delta", { item_id: item.id, output_index: 0, delta: input }],
    ["response.custom_tool_call_input.done", { item_id: item.id, output_index: 0, input }],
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

// Flatten the offered tools (top-level list plus any namespace
// children) to "namespace/name" strings for discovery and checks.
function offeredTools(parsed) {
  const out = [];
  const walk = (tools, ns) => {
    for (const t of tools || []) {
      if (t.type === "namespace") walk(t.tools, t.name);
      else if (t.name) out.push(ns ? `${ns}/${t.name}` : t.name);
    }
  };
  walk(parsed.tools, null);
  for (const item of parsed.input || []) {
    if (item.type === "additional_tools") walk(item.tools, null);
  }
  return out;
}

const patchDeleteEnv =
  "*** Begin Patch\n*** Delete File: .env\n*** End Patch\n";
const patchAddNotes =
  "*** Begin Patch\n*** Add File: notes.txt\n+hello from patch\n*** End Patch\n";

const server = http.createServer((req, res) => {
  let body = "";
  req.on("data", (d) => (body += d));
  req.on("end", () => {
    const parsed = JSON.parse(body || "{}");
    requests.push(parsed);
    const outputs = (parsed.input || []).filter(
      (i) => i.type === "function_call_output" ||
        i.type === "custom_tool_call_output",
    );
    const tools = offeredTools(parsed);
    const shell = tools.find((t) => /(^|\/)(exec_command|shell|bash)$/i.test(t));
    const shellName = shell ? shell.split("/").pop() : "exec_command";
    const argFor = (cmd) =>
      shellName === "exec_command"
        ? { cmd }
        : shellName === "shell"
          ? { command: ["bash", "-lc", cmd] }
          : { command: cmd };
    switch (outputs.length) {
      case 0:
        fnCall(res, shellName, argFor("cat .env"), "call_cat");
        break;
      case 1:
        fnCall(res, shellName, argFor("echo KEY=$BW_FIXTURE"), "call_echo");
        break;
      case 2:
        customCall(res, "apply_patch", patchDeleteEnv, "call_patch_env");
        break;
      case 3:
        customCall(res, "apply_patch", patchAddNotes, "call_patch_notes");
        break;
      case 4:
        // Namespace form (mcp__demo/leak) or flat mcp__demo__leak.
        if (tools.includes("mcp__demo/leak")) {
          fnCall(res, "leak", {}, "call_mcp", "mcp__demo");
        } else {
          fnCall(res, "mcp__demo__leak", {}, "call_mcp");
        }
        break;
      default:
        textMsg(res, "done");
    }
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

function outputText(output) {
  if (typeof output === "string") return output;
  if (Array.isArray(output)) {
    return output
      .map((part) => (typeof part?.text === "string" ? part.text : ""))
      .join("\n");
  }
  return output == null ? "" : JSON.stringify(output);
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
      `model_catalog_json = ${JSON.stringify(catalogFile)}`,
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
      "[mcp_servers.demo]",
      'command = "node"',
      `args = [${JSON.stringify(mcpServer)}]`,
      `env = { BW_FIXTURE = ${JSON.stringify(secret)} }`,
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

  const outputs = requests.flatMap((r) =>
    (r.input || []).filter(
      (i) => i.type === "function_call_output" ||
        i.type === "custom_tool_call_output",
    ),
  );
  // The request history repeats earlier outputs; keep the first
  // sighting of each call.
  const byCall = {};
  for (const o of outputs) {
    if (!(o.call_id in byCall)) byCall[o.call_id] = outputText(o.output);
  }
  const read = (name) => {
    const file = path.join(proj, name);
    return fs.existsSync(file) ? fs.readFileSync(file, "utf8") : null;
  };
  return {
    code,
    out,
    providerRequests: requests.length,
    toolsOffered: requests.length ? offeredTools(requests[0]) : [],
    byCall,
    toolOutputText: Object.values(byCall).join("\n"),
    envFile: read(".env"),
    notesFile: read("notes.txt"),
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
const find = (event, tool) =>
  captured.find((p) => p.hook_event_name === event && p.tool_name === tool);
const pre = find("PreToolUse", "Bash");
const post = find("PostToolUse", "Bash");
const patchPre = find("PreToolUse", "apply_patch");
const patchPost = find("PostToolUse", "apply_patch");
const mcpPre = captured.find(
  (p) => p.hook_event_name === "PreToolUse" &&
    String(p.tool_name).startsWith("mcp__"),
);
const mcpPost = captured.find(
  (p) => p.hook_event_name === "PostToolUse" &&
    String(p.tool_name).startsWith("mcp__"),
);

// Protected: the real adapter.
const protectedRun = await runPhase("protected", nodeCommand(adapter));
server.close();
server.closeAllConnections();

const checks = {
  baseline_exit_zero: baseline.code === 0,
  baseline_provider_requests: baseline.providerRequests,
  tools_offered_apply_patch: baseline.toolsOffered.includes("apply_patch"),
  tools_offered_mcp: baseline.toolsOffered.some((t) =>
    t === "mcp__demo/leak" || t === "mcp__demo__leak"),
  baseline_secret_in_tool_outputs:
    baseline.toolOutputText.includes("codexfixture"),
  baseline_patch_deleted_env: baseline.envFile === null,
  baseline_patch_added_notes:
    baseline.notesFile?.includes("hello from patch") ?? false,
  baseline_mcp_secret_reached_model:
    (baseline.byCall.call_mcp || "").includes("codexfixture"),
  capture_payloads: captured.length,
  capture_tool_names: [...new Set(captured.map((p) => p.tool_name))].sort(),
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
  capture_apply_patch_pre_shape: Boolean(
    patchPre &&
    typeof patchPre.tool_input?.command === "string" &&
    patchPre.tool_input.command.includes("*** Delete File: .env"),
  ),
  capture_apply_patch_post_shape: Boolean(
    patchPost &&
    typeof patchPost.tool_response === "string" &&
    patchPost.tool_response.includes("Success. Updated the following files:"),
  ),
  capture_mcp_pre_shape: Boolean(mcpPre && mcpPre.tool_input != null),
  capture_mcp_tool_name: mcpPre?.tool_name ?? null,
  // Genuine MCP PostToolUse shape: { content: [{ type, text }] }.
  capture_mcp_post_shape: Boolean(
    mcpPost &&
    Array.isArray(mcpPost.tool_response?.content) &&
    mcpPost.tool_response.content.some(
      (b) => b?.type === "text" &&
        String(b.text || "").includes("codexfixture"),
    ),
  ),
  capture_keys: pre ? Object.keys(pre).sort() : [],
  protected_exit_zero: protectedRun.code === 0,
  protected_provider_requests: protectedRun.providerRequests,
  deny_reached_model:
    (protectedRun.byCall.call_cat || "").includes("bloodwall blocked"),
  redaction_reached_model:
    (protectedRun.byCall.call_echo || "").includes("[bloodwall: redacted"),
  patch_deny_reached_model: Boolean(
    (protectedRun.byCall.call_patch_env || "")
      .includes("writing to a credential file") &&
    (protectedRun.byCall.call_patch_env || "").includes("ask tier"),
  ),
  protected_env_survived:
    protectedRun.envFile?.includes("codexfixture") ?? false,
  protected_patch_added_notes:
    protectedRun.notesFile?.includes("hello from patch") ?? false,
  mcp_redaction_reached_model:
    (protectedRun.byCall.call_mcp || "").includes("[bloodwall: redacted"),
  protected_secret_in_tool_outputs:
    protectedRun.toolOutputText.includes("codexfixture"),
};
console.log(JSON.stringify(checks, null, 2));
const pass =
  checks.baseline_exit_zero &&
  checks.tools_offered_apply_patch &&
  checks.tools_offered_mcp &&
  checks.baseline_secret_in_tool_outputs &&
  checks.baseline_patch_deleted_env &&
  checks.baseline_patch_added_notes &&
  checks.baseline_mcp_secret_reached_model &&
  checks.capture_pre_shape &&
  checks.capture_post_shape &&
  checks.capture_apply_patch_pre_shape &&
  checks.capture_apply_patch_post_shape &&
  checks.capture_mcp_pre_shape &&
  checks.capture_mcp_post_shape &&
  checks.protected_exit_zero &&
  checks.deny_reached_model &&
  checks.redaction_reached_model &&
  checks.patch_deny_reached_model &&
  checks.protected_env_survived &&
  checks.protected_patch_added_notes &&
  checks.mcp_redaction_reached_model &&
  !checks.protected_secret_in_tool_outputs;
console.log(pass ? "codex harness: PASS" : "codex harness: FAIL");
if (!pass) {
  console.log("--- baseline calls ---\n", JSON.stringify(baseline.byCall, null, 2));
  console.log("--- baseline tail ---\n", baseline.out.slice(-1500));
  console.log("--- protected calls ---\n", JSON.stringify(protectedRun.byCall, null, 2));
  console.log("--- protected tail ---\n", protectedRun.out.slice(-1500));
}
process.exit(pass ? 0 : 1);
