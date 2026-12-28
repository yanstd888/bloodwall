#!/usr/bin/env python3
"""Step-1+2 verification: real Claude Code + local mock Anthropic server.

PostToolUse scenarios (Bash, Read, MCP): tool output contains a
synthetic secret; the capture (next request the "model" received)
must show it redacted. PreToolUse scenarios: reading .env must be
denied before execution, and a destructive rm must ask (not run).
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
SECRET = "sk_" + "live_" + "step1fixture1234567890abcd"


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
        ENV_FILE=os.path.join(HARNESS, "work/.env"),
    )
    mock = subprocess.Popen(
        ["node", os.path.join(HARNESS, "mock-anthropic.mjs")],
        env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        time.sleep(0.7)
        cenv = dict(os.environ)
        cenv.update(
            CLAUDE_CONFIG_DIR=os.environ.get("BLOODWALL_HARNESS_CONFIG", os.path.join(HARNESS, "config")),
            ANTHROPIC_BASE_URL=f"http://127.0.0.1:{port}",
            ANTHROPIC_API_KEY="sk-ant-mock-local-only",
            ANTHROPIC_MODEL="claude-sonnet-4-5",
            BLOODWALL_HOME=os.path.join(HARNESS, "state"),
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
        leaked = SECRET in joined or "harnessfixture" in joined
        note = "bloodwall redacted" in body
        if name == "pre-deny":
            denied = "bloodwall blocked reading a credential file" in joined
            print(f"{name}: denied={denied} secret_leaked={leaked}")
            return denied and not leaked
        if name == "ask":
            kept = os.path.exists(os.path.join(HARNESS, "work/src/keep.txt"))
            asked = "bloodwall" in joined or "permission" in joined.lower()
            print(f"{name}: not_executed={kept} surfaced={asked}")
            return kept and asked
        print(f"{name}: tool_result redacted={redacted} secret_leaked={leaked} "
              f"additionalContext={note}")
        return redacted and not leaked
    finally:
        mock.terminate()


def main():
    ok = True
    ok &= run_scenario("bash", 18941, ["--allowedTools", "Bash"])
    ok &= run_scenario("read", 18942, ["--allowedTools", "Read"])
    # synthetic .env fixture, created at runtime (never committed)
    with open(os.path.join(HARNESS, "work/.env"), "w") as f:
        f.write("STRIPE_SECRET_KEY=" + "sk_" + "live_" + "harnessfixture1234567890\n")
    ok &= run_scenario("pre-deny", 18944, ["--allowedTools", "Read"])
    ok &= run_scenario("ask", 18945, ["--allowedTools", "Bash"])
    ok &= run_scenario("mcp", 18943, [
        "--allowedTools", "mcp__gate0__leak",
        "--mcp-config", os.path.join(GATE0, "work/mcp.json"),
    ])
    print("HARNESS", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
