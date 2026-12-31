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

Default --out is ~/bloodwall-consented-result.json in the
home directory (outside the checkout, so it cannot be
committed by accident even when run from the repo root, as
the guide instructs; the system temp directory is used if
home itself is inside the checkout). Exit 0 with 0 eligible
sessions: that is a recorded result, not an error. See
benchmark/COLLECTION_KIT.md
for the consent text, review checklist, and sharing rules.
"""
import getpass
import json
import os
import re
import subprocess
import sys
import tempfile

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


# Fixed schema text emitted by collect(). The privacy check must
# not treat these labels as leaked identity: a username such as
# "ben" occurs inside the required "benchmark" key and "ken"
# inside "tokens", and "owner"/"real" occur in the labels below.
# Keeping the strings in constants used to build the result keeps
# the allowlist in sync by construction.
_BENCHMARK_TITLE = ("consented real-session collection "
                    "(aggregates only)")
_LABELS = {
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
}
_CONSENT_SCOPE = ("local replay, aggregates-only JSON, "
                  "owner reviews before sharing")
_PRICES_SOURCE = "benchmark/prices.fixture.toml (illustrative)"
_PROXY_LABEL = "proxy, not task success"
_BLOCKER_TEMPLATE = (
    "no eligible real sessions on this machine: "
    "{total_files} session files across {stores} known "
    "local transcript stores, 0 replayable Claude Code / "
    "Codex / OpenCode sessions (env overrides "
    "$CLAUDE_CONFIG_DIR, $CODEX_HOME, $XDG_DATA_HOME "
    "honoured; mock/harness transcripts excluded). "
    "Real-session cost delta and injection FP rate remain "
    "unmeasured, not 0.")
# Fixed values emitted by injection_real_session_fp.measure() and
# real_session_replay.replay_sessions(). If their wording changes,
# this list goes stale and the check fails closed for a username
# matching a word in the new text -- the safe direction.
_SCHEMA_TEXT = frozenset({
    _BENCHMARK_TITLE, _CONSENT_SCOPE, _PRICES_SOURCE, _PROXY_LABEL,
    *_LABELS.values(),
    "owner-supplied-dir", "default-stores",      # replay_source
    "owner-attested-clean", "unlabelled",        # ground_truth
})


def _template_pattern(template):
    """Regex matching a fixed template with integer holes."""
    parts = re.split(r"\{[^}]+\}", template)
    return re.compile(r"\d+".join(map(re.escape, parts)))


_SCHEMA_TEMPLATES = (
    _template_pattern(_BLOCKER_TEMPLATE),
    _template_pattern(
        "fewer than {min_sessions} sessions with tool outputs; "
        "per-session distribution not anonymised enough"),
)


def _is_schema_text(value):
    return value in _SCHEMA_TEXT or any(
        pattern.fullmatch(value) for pattern in _SCHEMA_TEMPLATES)


def binary_version(binary):
    try:
        out = subprocess.run([binary, "version", "--json"],
                             capture_output=True, text=True,
                             timeout=10).stdout
        return json.loads(out).get("version", "unknown")
    except Exception:
        return "unknown"


def _string_values(node):
    """Yield string values in a decoded JSON tree (never keys:
    keys are fixed schema, not identity)."""
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for value in node.values():
            yield from _string_values(value)
    elif isinstance(node, (list, tuple)):
        for value in node:
            yield from _string_values(value)


def privacy_violations(serialised, forbidden):
    """Return labels of privacy checks the output fails.

    forbidden: literal strings that must not appear (home path,
    cwd, transcript dir, username). Paths are substring-checked
    against string values. The username is checked as a whole
    token in non-schema string values only, so fixed keys and
    labels ("benchmark", "tokens", "owner reviews") cannot
    false-positive for usernames like ben/ken/owner, while an
    actual identifying value ("ben", "/home/ben/x",
    "ben@example.com", "ben-project") still fails closed.
    Also rejects absolute-path and email shapes anywhere in the
    serialised result.
    """
    try:
        values = list(_string_values(json.loads(serialised)))
    except (TypeError, ValueError):
        values = [serialised]
    hits = []
    for label, value in forbidden:
        if not value or len(value) < 3:
            continue
        if label == "username":
            token = re.compile(r"(?<![A-Za-z0-9_])"
                               + re.escape(value)
                               + r"(?![A-Za-z0-9_])")
            leaked = any(token.search(text) for text in values
                         if not _is_schema_text(text))
        else:
            leaked = any(value in text for text in values)
        if leaked:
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
        "benchmark": _BENCHMARK_TITLE,
        "labels": dict(_LABELS),
        "consent": {
            "attested": True,
            "scope": _CONSENT_SCOPE,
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
        "prices_source": _PRICES_SOURCE,
    }
    if sessions:
        agg = replay_sessions(binary, sessions, prices)
        result["replay"] = agg
        result["task_success_proxy"] = {
            "label": _PROXY_LABEL,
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
        result["blocker"] = _BLOCKER_TEMPLATE.format(
            total_files=total_files, stores=len(inv))
    return result


def _inside_repo(path):
    repo = os.path.realpath(REPO)
    try:
        return os.path.commonpath(
            [os.path.realpath(path), repo]) == repo
    except ValueError:
        return False  # different Windows drive: outside by definition


def default_out_path():
    """Default result path: home directory, outside the checkout.

    The guide runs the kit from the checkout, so a cwd-relative
    default would land inside the repository and could be
    committed by accident. Home is outside unless the checkout
    itself is (or contains) home; then fall back to the system
    temp directory. The filename is also gitignored as a
    backstop for an explicit --out into the repo.
    """
    home = os.path.expanduser("~")
    if home and home != "~":
        candidate = os.path.join(
            home, "bloodwall-consented-result.json")
        if not _inside_repo(candidate):
            return os.path.abspath(candidate)
    try:
        temp = tempfile.gettempdir()
    except OSError:
        return None
    candidate = os.path.join(temp, "bloodwall-consented-result.json")
    if not _inside_repo(candidate):
        return os.path.abspath(candidate)
    return None


def main(argv):
    binary = os.path.abspath("./bloodwall")
    transcript_dir = None
    out_path = None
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
    if out_path is None:
        out_path = default_out_path()
        if out_path is None:
            print("No default output path outside the checkout; "
                  "specify --out FILE.", file=sys.stderr)
            return 2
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
    try:
        # Exclusive creation rejects existing files and symlinks, even
        # in a shared directory. Use owner-only permissions on POSIX.
        with open(out_path, "x", encoding="utf-8",
                  opener=lambda path, flags: os.open(path, flags, 0o600)) as fh:
            fh.write(serialised)
    except FileExistsError:
        print("Output already exists; specify a new --out FILE.",
              file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"Could not write result: {exc}", file=sys.stderr)
        return 2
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
