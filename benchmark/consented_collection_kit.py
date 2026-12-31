#!/usr/bin/env python3
"""Consented real-session collection kit (aggregates only).

This is the guided front door for the two real-session
measurements bloodwall cannot make on the maintainer machine
(0 eligible sessions there; see BENCHMARK.md "Not measured"):

- Q3 cost delta on real sessions (counterfactual replay estimate)
- injection false-positive / candidate flag rate on real sessions

It runs entirely on the session owner's machine. Nothing is
uploaded, no network is used, and transcript content is used
solely as local hook input. The only artefact is one JSON file
of aggregates that the owner reviews before deciding to share.

Consent gate: without --i-consent this script only inventories
(file counts/sizes per known store; no transcript content is
read) and prints what consent would cover. Replay happens only
with --i-consent. --assume-clean is a separate, stronger
attestation (the sessions contain no injection at all) and is
refused without --i-consent; without it, flagged outputs are
FP candidates and the FP rate stays null.

Privacy self-check: before writing, the serialised result is
scanned for the owner's home path, working directory, transcript
directory, username, absolute-path and email shapes. Any hit
fails closed: nothing is written. Per-session distributions are
suppressed below 5 sessions with tool outputs. Mock/harness
transcripts (anything inside this repository) are refused or
excluded and counted, never measured as real sessions.

Formats: Claude Code ($CLAUDE_CONFIG_DIR/projects), Codex
($CODEX_HOME/sessions + archived_sessions), OpenCode
($XDG_DATA_HOME/opencode storage/ records or opencode.db).
--transcript-dir DIR replays owner-supplied transcripts instead
(.jsonl sniffed per file; OpenCode store at DIR or DIR/opencode).

Usage:
  python3 benchmark/consented_collection_kit.py [path-to-bloodwall]
      [--i-consent] [--assume-clean] [--transcript-dir DIR]
      [--out FILE]

Default --out is ./bloodwall-consented-result.json in the
current directory (not in the repo, so it cannot be committed
by accident). Exit 0 with 0 eligible sessions: that is a
recorded result, not an error. See benchmark/COLLECTION_KIT.md
for the consent text, review checklist, and sharing rules.
"""
import getpass
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from injection_real_session_fp import measure as measure_fp  # noqa: E402
from real_session_replay import (  # noqa: E402
    MIN_PUBLISH_SESSIONS, REPO, discover_sessions, inventory,
    parse_prices, replay_sessions,
)

CONSENT_TEXT = """\
What --i-consent covers (read before passing it):
- Your local Claude Code / Codex / OpenCode transcripts are read
  on this machine only, and recorded tool outputs are replayed
  through the local bloodwall hook binary. No network, no upload.
- The output JSON contains aggregates only: counts, char totals,
  rates, tool buckets, and (only at >= 5 sessions with tool
  outputs) per-session distributions. No transcript content, no
  file paths, no session ids, no project names, no timestamps.
- You review the JSON before sharing anything. Share only that
  JSON, never the transcripts. Deleting the JSON before sharing
  withdraws consent completely; aggregates already shared and
  merged into published tables cannot be unmixed, which is why
  review happens first.
- --assume-clean additionally attests the sessions contain no
  injection at all, so flagged outputs count as false positives.
  Only pass it if that is true; otherwise the FP rate stays null
  and flagged outputs are reported as candidates.
"""


def binary_version(binary):
    try:
        out = subprocess.run([binary, "version", "--json"],
                             capture_output=True, text=True,
                             timeout=10).stdout
        return json.loads(out).get("version", "unknown")
    except Exception:
        return "unknown"


def privacy_violations(serialised, forbidden):
    """Return labels of privacy checks the output fails.

    forbidden: literal strings that must not appear (home path,
    cwd, transcript dir, username). Also rejects absolute-path
    and email shapes anywhere in the serialised result.
    """
    hits = []
    for label, value in forbidden:
        if value and len(value) >= 3 and value in serialised:
            hits.append(label)
    if re.search(r"(?<![\w.-])/(?:home|Users|root|tmp|var|etc)/",
                 serialised):
        hits.append("absolute-path-shape")
    if re.search(r"[A-Za-z]:\\\\", serialised):
        hits.append("windows-path-shape")
    if re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", serialised):
        hits.append("email-shape")
    return hits


def collect(binary, transcript_dir, assume_clean):
    """Run inventory + replay + FP measurement; return result dict."""
    inv = inventory()
    by_format, excluded_mock = discover_sessions(transcript_dir)
    sessions = [s for fmt in ("claude-code", "codex", "opencode")
                for s in by_format[fmt]]
    prices = parse_prices(os.path.join(REPO, "benchmark",
                                       "prices.fixture.toml"))
    result = {
        "benchmark": "consented real-session collection "
                     "(aggregates only)",
        "labels": {
            "inventory": "measured: files present on this machine",
            "cost_delta": "estimate: chars/4 tokens, fixture "
                          "prices, output tokens assumed unchanged",
            "candidate_flag_rate": "measured: flagged / tool "
                                   "outputs replayed in flag mode",
            "false_positive_rate": "measured only under "
                                   "--assume-clean attestation; "
                                   "otherwise null (unlabelled)",
            "task_success": "not measured by replay; mechanism "
                            "proxies only",
        },
        "consent": {
            "attested": True,
            "scope": "local replay, aggregates-only JSON, "
                     "owner reviews before sharing",
            "assume_clean_attested": bool(assume_clean),
            "min_publish_sessions": MIN_PUBLISH_SESSIONS,
        },
        "binary_version": binary_version(binary),
        "replay_source": ("owner-supplied-dir" if transcript_dir
                          else "default-stores"),
        "inventory_by_store": inv,
        "eligible_sessions_by_format": {
            fmt: len(by_format[fmt]) for fmt in by_format},
        "eligible_sessions": len(sessions),
        "excluded_mock_files": excluded_mock,
        "prices_source": "benchmark/prices.fixture.toml "
                         "(illustrative)",
    }
    if sessions:
        agg = replay_sessions(binary, sessions, prices)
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
        result["injection_fp"] = measure_fp(binary, sessions,
                                            assume_clean)
        result["blocker"] = None
    else:
        total_files = sum(e["session_files"] for e in inv.values())
        result["replay"] = None
        result["task_success_proxy"] = None
        result["injection_fp"] = measure_fp(binary, [], assume_clean)
        result["blocker"] = (
            "no eligible real sessions on this machine: "
            f"{total_files} session files across {len(inv)} known "
            "local transcript stores, 0 replayable Claude Code / "
            "Codex / OpenCode sessions (env overrides "
            "$CLAUDE_CONFIG_DIR, $CODEX_HOME, $XDG_DATA_HOME "
            "honoured; mock/harness transcripts excluded). "
            "Real-session cost delta and injection FP rate remain "
            "unmeasured, not 0.")
    return result


def main(argv):
    binary = os.path.abspath("./bloodwall")
    transcript_dir = None
    out_path = os.path.abspath("bloodwall-consented-result.json")
    consent = False
    assume_clean = False
    args = list(argv[1:])
    while args:
        arg = args.pop(0)
        if arg == "--i-consent":
            consent = True
        elif arg == "--assume-clean":
            assume_clean = True
        elif arg == "--transcript-dir":
            if not args:
                print("--transcript-dir needs a value", file=sys.stderr)
                return 2
            transcript_dir = args.pop(0)
        elif arg == "--out":
            if not args:
                print("--out needs a value", file=sys.stderr)
                return 2
            out_path = os.path.abspath(args.pop(0))
        elif arg.startswith("-"):
            print(f"unknown option: {arg}", file=sys.stderr)
            return 2
        else:
            binary = os.path.abspath(arg)
    if assume_clean and not consent:
        print("--assume-clean requires --i-consent: it is a "
              "separate attestation on top of consent, never a "
              "substitute for it.", file=sys.stderr)
        return 2
    if not consent:
        inv = inventory()
        print("Inventory only (no consent given; no transcript "
              "content read):")
        print(json.dumps({
            "inventory_by_store": inv,
            "session_files_total": sum(
                e["session_files"] for e in inv.values()),
        }, indent=2))
        print()
        print(CONSENT_TEXT)
        print("Re-run with --i-consent to replay locally and "
              "produce the aggregates-only JSON.")
        return 0
    try:
        result = collect(binary, transcript_dir, assume_clean)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    serialised = json.dumps(result, indent=2) + "\n"
    forbidden = [
        ("home-path", os.path.expanduser("~")),
        ("cwd", os.getcwd()),
        ("transcript-dir",
         os.path.abspath(transcript_dir) if transcript_dir else None),
        ("username", getpass.getuser()),
    ]
    violations = privacy_violations(serialised, forbidden)
    if violations:
        print("privacy self-check failed ("
              + ", ".join(violations)
              + "); nothing written. This is a bug: please report "
                "the check labels only, not the output.",
              file=sys.stderr)
        return 3
    with open(out_path, "w") as fh:
        fh.write(serialised)
    fp = result["injection_fp"]
    print(json.dumps({
        "eligible_sessions": result["eligible_sessions"],
        "eligible_sessions_by_format":
            result["eligible_sessions_by_format"],
        "tool_outputs": fp["tool_outputs"],
        "injection_flagged_outputs": fp["injection_flagged_outputs"],
        "candidate_flag_rate": fp["candidate_flag_rate"],
        "false_positive_rate": fp["false_positive_rate"],
        "blocker": result["blocker"],
    }, indent=2))
    print(f"\nWrote aggregates-only result to {out_path}")
    print("Review it before sharing: confirm it holds counts and "
          "rates only -- no content, paths, ids, or timestamps. "
          "Share only this JSON, never transcripts. Deleting it "
          "withdraws consent.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
