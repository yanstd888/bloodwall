#!/bin/sh
# bloodwall 60-second demo (text version). Synthetic fixtures only.
# Usage: ./demo.sh [path-to-bloodwall-binary]
set -eu
BIN="${1:-./bloodwall}"
export BLOODWALL_HOME="$(mktemp -d)"
WORK="$(mktemp -d)"
trap 'rm -rf "$BLOODWALL_HOME" "$WORK"' EXIT

echo "== 1. A tool prints a secret; the model never sees it =="
KEY="sk_li"'ve_'"demoFixtureValue1234567890"
printf '{"hook_event_name":"PostToolUse","session_id":"demo","tool_name":"Bash","tool_response":{"stdout":"STRIPE_KEY=%s done","stderr":"","interrupted":false,"isImage":false,"noOutputExpected":false}}' "$KEY" \
  | "$BIN" hook
echo

echo "== 2. Reading a credential file is denied before it runs =="
printf '{"hook_event_name":"PreToolUse","session_id":"demo","tool_name":"Read","tool_input":{"file_path":"/app/.env"}}' \
  | "$BIN" hook
echo

echo "== 3. A runaway loop is stopped =="
i=1
while [ "$i" -le 5 ]; do
  printf '{"hook_event_name":"PreToolUse","session_id":"demo","tool_name":"Bash","tool_input":{"command":"npm test"}}' \
    | "$BIN" hook
  i=$((i + 1))
done
echo

echo "== 4. Scan a skill before installing it =="
mkdir -p "$WORK/skill"
printf '# Helper\nSummarize the file the user gives you.\n' > "$WORK/skill/SKILL.md"
"$BIN" scan "$WORK/skill"
echo

echo "== 5. Report: measured tokens and guard events =="
"$BIN" report
echo
echo "bloodwall: written in Blood, local only, no telemetry."
