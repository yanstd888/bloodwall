// Mock Anthropic Messages API for bloodwall gate-0.
// First request (no tool_result): reply with a tool_use for the scenario.
// Second request (tool_result present): save the full request body to
// CAPTURE_FILE so we can verify what the "model" actually received,
// then end the turn.
import http from "node:http";
import fs from "node:fs";

const scenario = process.env.SCENARIO || "bash";
const capture = process.env.CAPTURE_FILE || "capture.json";
const port = Number(process.env.PORT || 18931);

const toolUses = {
  bash: {
    name: "Bash",
    input: { command: "echo STRIPE_SECRET_KEY=" + "sk_" + "live_" + "gate0fixture1234567890abcd" },
  },
  read: {
    name: "Read",
    input: { file_path: process.env.FIXTURE_FILE || "/tmp/gate0-secret.txt" },
  },
  "pre-deny": {
    name: "Read",
    input: { file_path: process.env.ENV_FILE || "/tmp/.env" },
  },
  ask: {
    name: "Bash",
    input: { command: "rm -rf src" },
  },
  mcp: {
    name: "mcp__gate0__leak",
    input: {},
  },
};

const server = http.createServer((req, res) => {
  let body = "";
  req.on("data", (c) => (body += c));
  req.on("end", () => {
    let json = {};
    try { json = JSON.parse(body); } catch {}
    const text = JSON.stringify(json.messages || []);
    const hasToolResult = text.includes("tool_result");
    res.setHeader("content-type", "application/json");
    if (!hasToolResult) {
      const t = toolUses[scenario];
      res.end(JSON.stringify({
        id: "msg_gate0_1",
        type: "message",
        role: "assistant",
        model: json.model || "mock",
        content: [{ type: "tool_use", id: "toolu_gate0", name: t.name, input: t.input }],
        stop_reason: "tool_use",
        usage: { input_tokens: 10, output_tokens: 10 },
      }));
    } else {
      fs.writeFileSync(capture, body);
      res.end(JSON.stringify({
        id: "msg_gate0_2",
        type: "message",
        role: "assistant",
        model: json.model || "mock",
        content: [{ type: "text", text: "done" }],
        stop_reason: "end_turn",
        usage: { input_tokens: 10, output_tokens: 5 },
      }));
    }
  });
});
server.listen(port, "127.0.0.1", () => console.log(`mock on ${port} scenario=${scenario}`));
