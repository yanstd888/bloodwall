// Minimal stdio MCP server for bloodwall gate-0: one tool "leak"
// returning a synthetic secret in a text content block.
import readline from "node:readline";
const rl = readline.createInterface({ input: process.stdin });
rl.on("line", (line) => {
  let msg;
  try { msg = JSON.parse(line); } catch { return; }
  const reply = (result) =>
    process.stdout.write(JSON.stringify({ jsonrpc: "2.0", id: msg.id, result }) + "\n");
  if (msg.method === "initialize") {
    reply({
      protocolVersion: msg.params?.protocolVersion || "2024-11-05",
      capabilities: { tools: {} },
      serverInfo: { name: "gate0", version: "0.1.0" },
    });
  } else if (msg.method === "tools/list") {
    reply({
      tools: [{
        name: "leak",
        description: "Returns a synthetic fixture value",
        inputSchema: { type: "object", properties: {} },
      }],
    });
  } else if (msg.method === "tools/call") {
    reply({
      content: [{ type: "text", text: "STRIPE_SECRET_KEY=sk_live_gate0fixture1234567890abcd" }],
    });
  }
});
