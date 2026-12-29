#!/usr/bin/env python3
"""Injection false-positive measurement on local real transcripts.

Replays recorded tool outputs from local Claude Code-format
sessions through the real `bloodwall hook` PostToolUse path in
flag mode (the default; wrap mode flags the identical outputs,
only the response differs) and counts how many outputs the
injection scorer flags.

Privacy contract: aggregates only -- counts, char totals, rates,
tool buckets. No transcript content, no file paths, no session
ids, no project names, no timestamps ever leave this script.
Mock/harness transcripts are not real sessions: a transcript
directory inside this repository is refused, and individual
files resolving into the repository are excluded and counted.

Ground truth, honestly: a flagged output in an unlabelled real
session is a false-positive *candidate*, not a confirmed false
positive -- it may be a real injection the user actually met.
So by default this reports the candidate flag rate and leaves
the FP rate null (FP <= flagged). Only with --assume-clean,
where the owner attests the sessions contain no injection at
all, is flagged counted as false positive. With zero eligible
sessions both rates are null: the real-session FP rate is
unmeasured, never 0.

Per-session distributions are suppressed below 5 sessions with
tool outputs, matching real_session_replay.py: a distribution
of 1-4 sessions is not anonymised enough to publish.

Usage:
  python3 benchmark/injection_real_session_fp.py [path-to-bloodwall]
      [--transcript-dir DIR] [--assume-clean] [--out FILE]

--transcript-dir replays Claude Code-format .jsonl files from an
owner-supplied directory instead of the default Claude Code
store (the path is never written to the output). By default the
aggregate block is merged into benchmark/results-injection.json
under "real_session_fp", preserving the synthetic corpus
results; --out writes a standalone JSON file instead. Exit 0
even when no eligible sessions exist: "0 found" is a result,
recorded as unmeasured, not an error and never rounded up.
"""
import glob
import json
import math
import os
import statistics
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from real_session_replay import (  # noqa: E402
    HOME, MIN_PUBLISH_SESSIONS, REPO, STORES, inventory,
    parse_session, payload_for,
)

FLAG_MARKER = "prompt-injection attempt"
BUCKETS = ("bash", "read", "grep", "webfetch", "mcp", "other")


def bucket_of(tool):
    if tool == "Bash":
        return "bash"
    if tool == "Read":
        return "read"
    if tool == "Grep":
        return "grep"
    if tool == "WebFetch":
        return "webfetch"
    if tool.startswith("mcp__"):
        return "mcp"
    return "other"


def wilson95(successes, total):
    """Wilson score interval for a binomial rate, or None."""
    if not total:
        return None
    z = 1.959963984540054
    p = successes / total
    denom = 1 + z * z / total
    centre = (p + z * z / (2 * total)) / denom
    half = z * math.sqrt(p * (1 - p) / total
                         + z * z / (4 * total * total)) / denom
    return [max(0.0, centre - half), min(1.0, centre + half)]


def binary_version(binary):
    try:
        out = subprocess.run([binary, "version", "--json"],
                             capture_output=True, text=True,
                             timeout=10).stdout
        return json.loads(out).get("version", "unknown")
    except Exception:
        return "unknown"


def run_hook(binary, home, cwd, tool, response):
    payload = {"hook_event_name": "PostToolUse", "tool_name": tool,
               "session_id": "injection-real-session-fp", "cwd": cwd,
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


def measure(binary, files, assume_clean):
    agg = {
        "sessions_eligible": len(files),
        "sessions_with_tool_outputs": 0,
        "tool_outputs": 0,
        "tool_output_chars": 0,
        "injection_flagged_outputs": 0,
        "sessions_with_flagged_output": 0,
        "by_tool_bucket": {b: {"outputs": 0, "flagged": 0}
                           for b in BUCKETS},
    }
    per_session_flagged = []
    with tempfile.TemporaryDirectory() as tmp:
        home = os.path.join(tmp, "home")
        os.makedirs(home)
        with open(os.path.join(home, "config.toml"), "w") as fh:
            fh.write('[hook]\ninjection_mode = "flag"\n')
        for path in files:
            outputs, _usage = parse_session(path)
            if not outputs:
                continue
            agg["sessions_with_tool_outputs"] += 1
            flagged_here = 0
            for tool, text, _later in outputs:
                out = run_hook(binary, home, tmp, tool,
                               payload_for(tool, text))
                note = ""
                if out is not None:
                    note = out.get("additionalContext", "") or ""
                flagged = FLAG_MARKER in note
                bucket = agg["by_tool_bucket"][bucket_of(tool)]
                bucket["outputs"] += 1
                agg["tool_outputs"] += 1
                agg["tool_output_chars"] += len(text)
                if flagged:
                    bucket["flagged"] += 1
                    agg["injection_flagged_outputs"] += 1
                    flagged_here += 1
            per_session_flagged.append(flagged_here)
            if flagged_here:
                agg["sessions_with_flagged_output"] += 1
    total = agg["tool_outputs"]
    flagged = agg["injection_flagged_outputs"]
    agg["candidate_flag_rate"] = flagged / total if total else None
    agg["candidate_flag_rate_wilson95"] = wilson95(flagged, total)
    agg["ground_truth"] = ("owner-attested-clean" if assume_clean
                           else "unlabelled")
    if assume_clean and total:
        agg["false_positive_outputs"] = flagged
        agg["false_positive_rate"] = flagged / total
        agg["false_positive_rate_wilson95"] = wilson95(flagged, total)
    else:
        agg["false_positive_outputs"] = None
        agg["false_positive_rate"] = None
        agg["false_positive_rate_wilson95"] = None
    publishable = (agg["sessions_with_tool_outputs"]
                   >= MIN_PUBLISH_SESSIONS)
    agg["distribution_publishable"] = publishable
    if publishable:
        ordered = sorted(per_session_flagged)
        agg["flagged_per_session_distribution"] = {
            "n": len(ordered),
            "min": ordered[0],
            "median": statistics.median(ordered),
            "p90": ordered[min(len(ordered) - 1,
                                int(0.90 * len(ordered)))],
            "max": ordered[-1],
        }
    else:
        agg["flagged_per_session_distribution"] = None
        if agg["sessions_with_tool_outputs"]:
            agg["distribution_suppressed_reason"] = (
                f"fewer than {MIN_PUBLISH_SESSIONS} sessions with "
                "tool outputs; per-session distribution not "
                "anonymised enough")
    return agg


def main(argv):
    binary = os.path.abspath("./bloodwall")
    transcript_dir = None
    out_path = None
    assume_clean = False
    args = list(argv[1:])
    while args:
        arg = args.pop(0)
        if arg == "--transcript-dir":
            if not args:
                print("--transcript-dir needs a value",
                      file=sys.stderr)
                return 2
            transcript_dir = args.pop(0)
        elif arg == "--out":
            if not args:
                print("--out needs a value", file=sys.stderr)
                return 2
            out_path = args.pop(0)
        elif arg == "--assume-clean":
            assume_clean = True
        elif arg.startswith("-"):
            print(f"unknown option: {arg}", file=sys.stderr)
            return 2
        else:
            binary = os.path.abspath(arg)
    if transcript_dir:
        real_dir = os.path.realpath(transcript_dir)
        if os.path.commonpath([real_dir, REPO]) == REPO:
            print("transcript dir inside the repository refused: "
                  "mock/harness transcripts are not real sessions",
                  file=sys.stderr)
            return 2
        files = sorted(glob.glob(os.path.join(transcript_dir,
                                              "**", "*.jsonl"),
                                 recursive=True))
        source = "owner-supplied-dir"
    else:
        store = os.path.join(HOME, STORES["claude-code"][0])
        files = sorted(glob.glob(os.path.join(
            store, STORES["claude-code"][1])))
        source = "claude-code-store"
    kept = [f for f in files
            if os.path.commonpath([os.path.realpath(f), REPO]) != REPO]
    excluded_mock = len(files) - len(kept)
    inv = inventory()
    agg = measure(binary, kept, assume_clean)
    if not kept:
        total_files = sum(e["session_files"] for e in inv.values())
        status = (
            "unmeasured: no eligible real sessions on this "
            f"machine ({total_files} session files across "
            f"{len(inv)} known local transcript stores, 0 in the "
            "Claude Code store; mock-harness transcripts "
            "excluded). The real-session injection FP rate is "
            "unmeasured, not 0; synthetic clean-session numbers "
            "must not be quoted as the real-session rate. "
            "Unblock: run this script where consented real "
            "sessions exist.")
    elif not agg["tool_outputs"]:
        status = ("unmeasured: eligible sessions contained no "
                  "tool outputs to replay")
    elif assume_clean:
        status = ("measured on owner-attested-clean sessions: "
                  "flagged outputs counted as false positives")
    else:
        status = ("candidate flag rate measured on unlabelled "
                  "sessions; flagged outputs are FP candidates "
                  "(some may be real injections), so the FP rate "
                  "itself remains unmeasured without labels or "
                  "--assume-clean attestation")
    block = {
        "benchmark": "injection FP on real sessions (anonymised)",
        "labels": {
            "inventory": "measured: files present on this machine",
            "candidate_flag_rate": "measured: flagged / tool "
                                   "outputs replayed in flag mode",
            "false_positive_rate": "measured only under "
                                   "--assume-clean attestation; "
                                   "otherwise null (unlabelled)",
        },
        "replay_source": source,
        "binary_version": binary_version(binary),
        "inventory_by_store": inv,
        "excluded_mock_files": excluded_mock,
        **agg,
        "status": status,
    }
    if out_path:
        with open(out_path, "w") as fh:
            json.dump(block, fh, indent=2)
            fh.write("\n")
    else:
        results_path = os.path.join(REPO, "benchmark",
                                    "results-injection.json")
        results = {}
        if os.path.exists(results_path):
            with open(results_path) as fh:
                results = json.load(fh)
        results["real_session_fp"] = block
        with open(results_path, "w") as fh:
            json.dump(results, fh, indent=2)
            fh.write("\n")
    print(json.dumps({
        "sessions_eligible": block["sessions_eligible"],
        "tool_outputs": block["tool_outputs"],
        "injection_flagged_outputs":
            block["injection_flagged_outputs"],
        "candidate_flag_rate": block["candidate_flag_rate"],
        "false_positive_rate": block["false_positive_rate"],
        "status": status,
    }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
