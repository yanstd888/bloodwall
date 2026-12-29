#!/usr/bin/env python3
"""Real-session inventory + counterfactual replay (anonymised).

Inventories the local transcript stores of common coding agents and,
for Claude Code-format sessions, replays each recorded tool output
through the real `bloodwall hook` PostToolUse path (flag mode) to
price the counterfactual against no bloodwall.

Privacy contract: the output contains aggregates only -- counts,
byte/char totals, distributions. No transcript content, no file
paths, no session ids, no project names, no timestamps ever leave
this script. Run it on your own machine; publish only the JSON.

Labels, honestly:
- inventory counts are MEASURED (files present on this machine);
- cost delta is an ESTIMATE (chars/4 tokens, fixture prices,
  output tokens assumed unchanged, note re-billing assumed;
  transcripts keep only tool-result text, so the original
  tool_response shape is reconstructed per tool name);
- task success is NOT measured by replay: a transcript cannot show
  what the model would have done with redacted/flagged output.
  Only mechanism proxies (outputs redacted/flagged, sessions
  affected) are reported. Real task success needs repeated
  real-model runs with and without bloodwall (spec 24.5).
- distributions are suppressed below 5 sessions: a per-session
  distribution of 1-4 sessions is not anonymised enough to publish.

Usage:
  python3 benchmark/real_session_replay.py [path-to-bloodwall]
      [--transcript-dir DIR] [--out FILE]

--transcript-dir replays Claude Code-format .jsonl files from an
owner-supplied directory instead of the default store (the path is
never written to the output). Default output:
benchmark/results-real-sessions.json. Exit 0 even when no eligible
sessions exist: "0 found" is a result, recorded as a blocker, not
an error and never rounded up.
"""
import glob
import json
import os
import statistics
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.path.expanduser("~")
MIN_PUBLISH_SESSIONS = 5
FLAG_MARKER = "prompt-injection attempt"

# label -> (store dir, session-file glob). Generic product locations;
# only the label and aggregate counts are ever reported.
STORES = {
    "claude-code": (".claude/projects", "*/*.jsonl"),
    "codex": (".codex/sessions", "**/*.jsonl"),
    "codex-archived": (".codex/archived_sessions", "**/*.jsonl"),
    "opencode": (".local/share/opencode", "**/*.jsonl"),
    "continue": (".continue/sessions", "*.json"),
    "cline": (".config/Code/User/globalStorage/"
              "saoudrizwan.claude-dev/tasks", "**/*.json"),
    "roo-code": (".config/Code/User/globalStorage/"
                 "rooveterinaryinc.roo-cline/tasks", "**/*.json"),
    "gemini-cli": (".gemini/tmp", "**/*.json"),
    "qwen-code": (".qwen/tmp", "**/*.json"),
    "cursor": (".cursor/projects", "**/*.jsonl"),
}
CLASSES = ["input", "cache_write_5m", "cache_write_1h",
           "cache_read", "output"]


def inventory():
    out = {}
    for label, (rel, pattern) in STORES.items():
        store = os.path.join(HOME, rel)
        files = sorted(glob.glob(os.path.join(store, pattern),
                                  recursive=True))
        entry = {
            "store_present": os.path.isdir(store),
            "session_files": len(files),
            "bytes": sum(os.path.getsize(f) for f in files
                         if os.path.isfile(f)),
        }
        if label == "claude-code":
            entry["projects"] = len({os.path.dirname(f) for f in files})
        out[label] = entry
    return out


def parse_prices(path):
    price = {}
    for line in open(path):
        line = line.strip()
        if "_micro_usd_per_1m" in line and "=" in line:
            key, _, val = line.partition("=")
            price[key.strip().replace("_micro_usd_per_1m", "")] = int(val)
    missing = [c for c in CLASSES if c not in price]
    if missing:
        raise RuntimeError(f"prices fixture missing classes: {missing}")
    return price


def text_of(content):
    """Tool-result text: a string, or text blocks joined. Else None."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = [b["text"] for b in content
                 if isinstance(b, dict) and b.get("type") == "text"
                 and isinstance(b.get("text"), str)]
        if parts:
            return "\n".join(parts)
    return None


def parse_session(path):
    """Return (tool_outputs, usage_totals) from one transcript.

    tool_outputs: [(tool_name, text, later_assistant_turns)].
    Only structure and lengths are kept by callers; text is used
    solely as hook input on this machine.
    """
    tool_names = {}
    outputs = []          # [name, text, assistant_turns_seen_at_insert]
    assistant_turns = 0
    usage = {k: 0 for k in ("input_tokens", "cache_creation_input_tokens",
                             "cache_read_input_tokens", "output_tokens")}
    usage_seen = False
    usage_ids = set()
    turn_ids = set()
    with open(path, errors="ignore") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(obj, dict):
                continue
            msg = obj.get("message")
            if not isinstance(msg, dict):
                continue
            message_id = msg.get("id")
            if not isinstance(message_id, str):
                message_id = None
            real = msg.get("model") != "<synthetic>"
            if (real and isinstance(msg.get("usage"), dict)
                    and message_id not in usage_ids):
                if message_id:
                    usage_ids.add(message_id)
                usage_seen = True
                for k in usage:
                    v = msg["usage"].get(k)
                    if isinstance(v, int):
                        usage[k] += v
            content = msg.get("content")
            if msg.get("role") == "assistant":
                if real and message_id not in turn_ids:
                    assistant_turns += 1
                    if message_id:
                        turn_ids.add(message_id)
                if isinstance(content, list):
                    for b in content:
                        if (isinstance(b, dict)
                                and b.get("type") == "tool_use"):
                            tool_names[b.get("id")] = b.get("name") or "tool"
            elif msg.get("role") == "user" and isinstance(content, list):
                for b in content:
                    if (isinstance(b, dict)
                            and b.get("type") == "tool_result"):
                        text = text_of(b.get("content"))
                        if text is not None:
                            outputs.append([
                                tool_names.get(b.get("tool_use_id"), "tool"),
                                text, assistant_turns])
    result = [(name, text, assistant_turns - seen)
              for name, text, seen in outputs]
    return result, (usage if usage_seen else None)


def payload_for(tool, text):
    """Reconstruct the tool_response shape the hook saw live.

    Transcripts store only the model-visible text; shapes mirror
    benchmark/cost_delta_replay.py. Unknown tools replay as a bare
    string, which the hook may pass through untouched -- counted
    as-is, never assumed redacted.
    """
    if tool == "Bash":
        return {"stdout": text, "stderr": "", "interrupted": False,
                "isImage": False}
    if tool == "Read":
        return {"type": "text", "file": {"filePath": "/replay",
                "content": text, "numLines": text.count("\n") + 1,
                "startLine": 1,
                "totalLines": text.count("\n") + 1}}
    if tool == "Grep":
        return {"mode": "content", "numFiles": 1, "content": text,
                "numLines": text.count("\n") + 1}
    if tool == "WebFetch":
        return {"url": "https://example.invalid/", "code": 200,
                "result": text}
    if tool.startswith("mcp__"):
        return [{"type": "text", "text": text}]
    return text


def string_chars(value):
    if isinstance(value, str):
        return len(value)
    if isinstance(value, dict):
        return sum(string_chars(v) for v in value.values())
    if isinstance(value, list):
        return sum(string_chars(v) for v in value)
    return 0


def run_hook(binary, home, cwd, tool, response):
    payload = {"hook_event_name": "PostToolUse", "tool_name": tool,
               "session_id": "real-session-replay", "cwd": cwd,
               "tool_input": {}, "tool_response": response}
    env = dict(os.environ, BLOODWALL_HOME=home)
    r = subprocess.run([binary, "hook"], input=json.dumps(payload),
                       capture_output=True, text=True, env=env,
                       timeout=60)
    if r.returncode != 0:
        raise RuntimeError(f"hook rc={r.returncode}")
    if not r.stdout.strip():
        return None
    return json.loads(r.stdout)["hookSpecificOutput"]


def class_tokens(delta_chars, profile, later_turns, divisor=4):
    tokens = delta_chars / divisor
    out = {c: 0.0 for c in CLASSES}
    if later_turns == 0:
        return out
    if profile == "no-cache":
        out["input"] = tokens * later_turns
    else:
        out["cache_write_5m" if profile == "cache-5m"
            else "cache_write_1h"] = tokens
        out["cache_read"] = tokens * (later_turns - 1)
    return out


def price_usd(class_tok, prices):
    return sum(class_tok[c] * prices[c] for c in CLASSES) / 1e12


def distribution(values):
    if not values:
        return None
    s = sorted(values)
    def pct(p):
        return s[min(len(s) - 1, int(p * len(s)))]
    return {"n": len(s), "min": s[0], "p10": pct(0.10),
            "median": statistics.median(s), "p90": pct(0.90),
            "max": s[-1], "mean": statistics.mean(s),
            "sessions_cost_more": sum(1 for v in s if v > 0),
            "sessions_cost_less": sum(1 for v in s if v < 0),
            "sessions_unchanged": sum(1 for v in s if v == 0)}


def replay(binary, files, prices):
    per_session = {p: [] for p in ("no-cache", "cache-5m", "cache-1h")}
    agg = {"sessions": 0, "sessions_with_tool_outputs": 0,
           "tool_outputs": 0, "raw_chars": 0, "updated_chars": 0,
           "note_chars": 0, "outputs_redacted_or_rewritten": 0,
           "outputs_flagged": 0, "sessions_affected": 0,
           "usage_totals_measured": None}
    usage_sum = None
    with tempfile.TemporaryDirectory() as tmp:
        home = os.path.join(tmp, "home")
        os.makedirs(home)
        for path in files:
            outputs, usage = parse_session(path)
            agg["sessions"] += 1
            if usage is not None:
                usage_sum = usage if usage_sum is None else {
                    k: usage_sum[k] + usage[k] for k in usage}
            if not outputs:
                continue
            agg["sessions_with_tool_outputs"] += 1
            affected = False
            delta = {p: 0.0 for p in per_session}
            for tool, text, later in outputs:
                response = payload_for(tool, text)
                out = run_hook(binary, home, tmp, tool, response)
                updated = response
                note = ""
                if out is not None:
                    updated = out.get("updatedToolOutput", response)
                    note = out.get("additionalContext", "") or ""
                raw_chars = string_chars(response)
                upd_chars = string_chars(updated)
                agg["tool_outputs"] += 1
                agg["raw_chars"] += raw_chars
                agg["updated_chars"] += upd_chars
                agg["note_chars"] += len(note)
                if updated != response:
                    agg["outputs_redacted_or_rewritten"] += 1
                    affected = True
                if FLAG_MARKER in note:
                    agg["outputs_flagged"] += 1
                    affected = True
                d_chars = (upd_chars - raw_chars) + len(note)
                for profile in per_session:
                    delta[profile] += price_usd(
                        class_tokens(d_chars, profile, later), prices)
            if affected:
                agg["sessions_affected"] += 1
            for profile in per_session:
                per_session[profile].append(delta[profile])
    agg["usage_totals_measured"] = usage_sum
    publishable = agg["sessions_with_tool_outputs"] >= MIN_PUBLISH_SESSIONS
    agg["distribution_publishable"] = publishable
    agg["cost_delta_usd_per_session_estimate"] = (
        {p: distribution(v) for p, v in per_session.items()}
        if publishable else None)
    if not publishable and agg["sessions_with_tool_outputs"]:
        agg["distribution_suppressed_reason"] = (
            f"fewer than {MIN_PUBLISH_SESSIONS} sessions with tool "
            "outputs; per-session distribution not anonymised enough")
    return agg


def main(argv):
    binary = os.path.abspath("./bloodwall")
    transcript_dir = None
    out_path = os.path.join(REPO, "benchmark",
                            "results-real-sessions.json")
    args = list(argv[1:])
    while args:
        a = args.pop(0)
        if a == "--transcript-dir":
            transcript_dir = args.pop(0)
        elif a == "--out":
            out_path = args.pop(0)
        else:
            binary = os.path.abspath(a)
    prices = parse_prices(os.path.join(REPO, "benchmark",
                                       "prices.fixture.toml"))
    inv = inventory()
    if transcript_dir:
        files = sorted(glob.glob(os.path.join(transcript_dir,
                                              "**", "*.jsonl"),
                                 recursive=True))
        source = "owner-supplied-dir"
    else:
        store = os.path.join(HOME, STORES["claude-code"][0])
        files = sorted(glob.glob(os.path.join(
            store, STORES["claude-code"][1])))
        source = "claude-code-store"
    result = {
        "benchmark": "real-session inventory + replay (anonymised)",
        "labels": {
            "inventory": "measured: files present on this machine",
            "cost_delta": "estimate: chars/4 tokens, fixture prices, "
                          "output tokens assumed unchanged",
            "task_success": "not measured by replay; mechanism "
                            "proxies only (see task_success_proxy)",
        },
        "replay_source": source,
        "inventory_by_store": inv,
        "eligible_claude_format_sessions": len(files),
        "prices_source": "benchmark/prices.fixture.toml (illustrative)",
    }
    if files:
        agg = replay(binary, files, prices)
        result["replay"] = agg
        result["task_success_proxy"] = {
            "label": "proxy, not task success",
            "outputs_redacted_or_rewritten":
                agg["outputs_redacted_or_rewritten"],
            "outputs_flagged": agg["outputs_flagged"],
            "sessions_affected": agg["sessions_affected"],
            "sessions_with_tool_outputs":
                agg["sessions_with_tool_outputs"],
        }
        result["blocker"] = None
    else:
        total_files = sum(e["session_files"] for e in inv.values())
        result["replay"] = None
        result["task_success_proxy"] = None
        result["blocker"] = (
            "no eligible real sessions on this machine: "
            f"{total_files} session files across "
            f"{len(inv)} known local transcript stores, "
            "0 in the Claude Code store. Cost delta and task "
            "success on real sessions remain unmeasured; synthetic "
            "Q3 / mock Q4 numbers must not be quoted as real-session "
            "results. Unblock: run this script where consented, "
            "anonymised real sessions exist.")
    with open(out_path, "w") as fh:
        json.dump(result, fh, indent=2)
        fh.write("\n")
    print(json.dumps({k: result[k] for k in
                      ("eligible_claude_format_sessions", "blocker")},
                     indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
