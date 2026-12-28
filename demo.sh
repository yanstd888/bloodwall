#!/bin/sh
# bloodwall 60-second demo (text version). Synthetic fixtures only.
# Usage: ./demo.sh [path-to-bloodwall-binary]
set -eu
SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
BIN="${1:-$SCRIPT_DIR/bloodwall}"
fail() { echo "demo check failed: $1" >&2; exit 1; }
if [ ! -x "$BIN" ] && ! command -v "$BIN" >/dev/null 2>&1; then
  echo "demo: bloodwall binary not found at '$BIN'." >&2
  echo "Build it first:  BLOOD_CPU=generic blood build -o bloodwall" >&2
  echo "or download a release binary, rename it to bloodwall on" >&2
  echo "your PATH, and pass its path:  ./demo.sh /path/to/bloodwall" >&2
  exit 1
fi
export BLOODWALL_HOME="$(mktemp -d)"
WORK="$(mktemp -d)"
trap 'rm -rf "$BLOODWALL_HOME" "$WORK"' EXIT

echo "== 1. A tool prints a secret; the model never sees it =="
KEY="sk_li"'ve_'"demoFixtureValue1234567890"
OUT="$(printf '{"hook_event_name":"PostToolUse","session_id":"demo","tool_name":"Bash","tool_response":{"stdout":"STRIPE_KEY=%s done","stderr":"","interrupted":false,"isImage":false,"noOutputExpected":false}}' "$KEY" | "$BIN" hook)"
echo "$OUT"
case "$OUT" in *"[bloodwall: redacted stripe-secret-key]"*) ;; *) fail "secret was not redacted";; esac
case "$OUT" in *"$KEY"*) fail "secret leaked";; esac
echo

echo "== 2. Reading a credential file is denied before it runs =="
OUT="$(printf '{"hook_event_name":"PreToolUse","session_id":"demo","tool_name":"Read","tool_input":{"file_path":"/app/.env"}}' | "$BIN" hook)"
echo "$OUT"
case "$OUT" in *'"permissionDecision":"deny"'*) ;; *) fail ".env read was not denied";; esac
echo

echo "== 3. A runaway loop is stopped =="
OUT=""
i=1
while [ "$i" -le 5 ]; do
  OUT="$(printf '{"hook_event_name":"PreToolUse","session_id":"demo","tool_name":"Bash","tool_input":{"command":"npm test"}}' \
    | "$BIN" hook)"
  [ -n "$OUT" ] && echo "$OUT"
  i=$((i + 1))
done
case "$OUT" in *'"permissionDecision":"deny"'*'runaway loop'*) ;; *) fail "5th identical call was not denied as a loop";; esac
echo

echo "== 4. Scan a skill before installing it =="
mkdir -p "$WORK/skill"
printf '# Helper\nSummarize the file the user gives you.\n' > "$WORK/skill/SKILL.md"
OUT="$("$BIN" scan "$WORK/skill")"
echo "$OUT"
case "$OUT" in *"summary: 0 high, 0 medium, 0 low"*) ;; *) fail "clean skill did not scan clean";; esac
case "$OUT" in *"pinned:"*) ;; *) fail "clean skill was not hash-pinned";; esac
echo

echo "== 5. Report: measured tokens and guard events =="
# Isolated synthetic transcript: the demo never reads your real
# Claude Code transcripts (re-audit 2).
mkdir -p "$WORK/transcripts/demo-project"
printf '%s\n' '{"type":"assistant","timestamp":"2026-12-28T00:00:00Z","message":{"id":"msg_demo_1","model":"claude-sonnet-4-5","usage":{"input_tokens":1200,"cache_creation_input_tokens":300,"cache_read_input_tokens":48000,"output_tokens":450}}}' \
  > "$WORK/transcripts/demo-project/session.jsonl"
OUT="$(BLOODWALL_TRANSCRIPTS="$WORK/transcripts" "$BIN" report)"
echo "$OUT"
case "$OUT" in *"total measured tokens: 49950"*) ;; *) fail "report token total mismatch";; esac
case "$OUT" in *"secrets redacted: 1"*) ;; *) fail "report did not count the redaction";; esac
case "$OUT" in *"loop stopped 1"*) ;; *) fail "report did not count the loop stop";; esac
echo
echo "bloodwall: written in Blood, local only, no telemetry."
