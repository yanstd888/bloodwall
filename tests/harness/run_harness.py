#!/usr/bin/env python3
"""Step-1+2 verification: real Claude Code + local mock Anthropic server.

PostToolUse scenarios (Bash, Read, MCP): tool output contains a
synthetic secret; the capture (next request the "model" received)
must show it redacted. PreToolUse scenarios: reading .env must be
denied before execution, and a destructive rm must ask (not run).
"""
import json
import os
import socket
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GATE0 = os.environ.get("BLOODWALL_GATE0", "/home/hatch/workspace/bloodwall-gate0")
CLAUDE = os.environ.get("CLAUDE_BIN", os.path.join(GATE0, "claude-cli/node_modules/.bin/claude"))
HARNESS = os.path.join(REPO, "tests/harness")
SECRET = "sk_" + "live_" + "step1fixture1234567890abcd"


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def run_scenario(name, port, extra_args):
    port = free_port()  # never a fixed port another process may hold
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
        # Readiness: the mock we spawned must be listening.
        # If it died (e.g. bind failure), fail instead of
        # talking to whatever else holds a port.
        deadline = time.time() + 10
        while True:
            if mock.poll() is not None:
                print(name, "FAIL mock exited early rc", mock.returncode)
                return False
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                    break
            except OSError:
                if time.time() > deadline:
                    print(name, "FAIL mock never listened on", port)
                    return False
                time.sleep(0.05)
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
        # Leak check covers the whole capture except tool_use
        # blocks (the bash scenario's own command names the
        # fixture). additionalContext leaks count too.
        scrubbed = json.loads(body)
        for msg in scrubbed.get("messages", []):
            if isinstance(msg.get("content"), list):
                msg["content"] = [b for b in msg["content"]
                                  if not (isinstance(b, dict) and b.get("type") == "tool_use")]
        leaked = any(x in json.dumps(scrubbed)
                     for x in (SECRET, "harnessfixture", "gate0fixture", "step1fixture"))
        note = "bloodwall redacted" in body
        if name == "pre-deny":
            denied = "bloodwall blocked reading a credential file" in joined
            print(f"{name}: denied={denied} secret_leaked={leaked}")
            return denied and not leaked
        if name == "ask":
            kept = os.path.exists(os.path.join(HARNESS, "work/src/keep.txt"))
            asked = "bloodwall" in joined
            print(f"{name}: not_executed={kept} surfaced={asked}")
            return kept and asked
        print(f"{name}: tool_result redacted={redacted} secret_leaked={leaked} "
              f"additionalContext={note}")
        return redacted and not leaked and note
    finally:
        mock.terminate()
        try:
            mock.wait(timeout=5)
        except subprocess.TimeoutExpired:
            mock.kill()


def main():
    # Fixtures are created, not assumed (re-audit 4).
    os.makedirs(os.path.join(HARNESS, "work/src"), exist_ok=True)
    with open(os.path.join(HARNESS, "work/secret.txt"), "w") as f:
        f.write("STRIPE_SECRET_KEY=" + SECRET + "\n")
    with open(os.path.join(HARNESS, "work/src/keep.txt"), "w") as f:
        f.write("keep\n")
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
        "--mcp-config", os.environ.get(
            "BLOODWALL_MCP_CONFIG", os.path.join(GATE0, "work/mcp.json")),
    ])
    print("HARNESS", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
