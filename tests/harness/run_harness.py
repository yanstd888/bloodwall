#!/usr/bin/env python3
"""Step-1 verification: real Claude Code + local mock Anthropic server.

For each scenario (Bash, Read, MCP) the mock asks the agent to run a
tool whose output contains a synthetic secret. The capture file is
the next request the "model" received; the secret must be redacted
there. Reuses the gate-0 mock/MCP server read-only.
"""
import json
import os
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GATE0 = "/home/hatch/workspace/bloodwall-gate0"
CLAUDE = os.path.join(GATE0, "claude-cli/node_modules/.bin/claude")
HARNESS = os.path.join(REPO, "tests/harness")
SECRET = "sk_live_"


def run_scenario(name, port, extra_args):
    capture = os.path.join(HARNESS, f"capture-{name}.json")
    if os.path.exists(capture):
        os.remove(capture)
    env = dict(os.environ)
    env.update(
        SCENARIO=name,
        CAPTURE_FILE=capture,
        PORT=str(port),
        FIXTURE_FILE=os.path.join(HARNESS, "work/secret.txt"),
    )
    mock = subprocess.Popen(
        ["node", os.path.join(GATE0, "mock-anthropic.mjs")],
        env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        time.sleep(0.7)
        cenv = dict(os.environ)
        cenv.update(
            CLAUDE_CONFIG_DIR=os.path.join(HARNESS, "config"),
            ANTHROPIC_BASE_URL=f"http://127.0.0.1:{port}",
            ANTHROPIC_API_KEY="sk-ant-mock-local-only",
            ANTHROPIC_MODEL="claude-sonnet-4-5",
        )
        cmd = [CLAUDE, "-p", "run the tool", "--model", "claude-sonnet-4-5"] + extra_args
        r = subprocess.run(cmd, env=cenv, cwd=os.path.join(HARNESS, "work"),
                           capture_output=True, text=True, timeout=120)
        if not os.path.exists(capture):
            print(name, "FAIL no capture; claude rc", r.returncode)
            print((r.stdout + r.stderr)[-800:])
            return False
        body = open(capture).read()
        data = json.loads(body)
        tool_results = []
        for msg in data.get("messages", []):
            content = msg.get("content")
            if isinstance(content, list):
                for block in content:
                    if isinstance(block, dict) and block.get("type") == "tool_result":
                        tool_results.append(json.dumps(block))
        joined = "\n".join(tool_results)
        redacted = "[bloodwall: redacted stripe-secret-key]" in joined
        leaked = SECRET in joined
        note = "bloodwall redacted" in body
        print(f"{name}: tool_result redacted={redacted} secret_leaked={leaked} "
              f"additionalContext={note}")
        return redacted and not leaked
    finally:
        mock.terminate()


def main():
    ok = True
    ok &= run_scenario("bash", 18941, ["--allowedTools", "Bash"])
    ok &= run_scenario("read", 18942, ["--allowedTools", "Read"])
    ok &= run_scenario("mcp", 18943, [
        "--allowedTools", "mcp__gate0__leak",
        "--mcp-config", os.path.join(GATE0, "work/mcp.json"),
    ])
    print("HARNESS", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
