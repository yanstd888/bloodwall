# Consented real-session collection kit

bloodwall's real-session numbers are **unmeasured**: the
maintainer machine has 0 eligible real sessions (see
[BENCHMARK.md](../BENCHMARK.md), "Not measured"), so the Q3
cost delta and the injection false-positive rate on real
sessions are null, not 0. Synthetic/mock numbers exist and are
labelled as such; they must not be quoted as real-session
results.

This kit is how that changes without anyone handing over
transcripts. It runs entirely on the session owner's machine,
replays recorded tool outputs through the local `bloodwall
hook` binary, and produces one aggregates-only JSON file that
the owner reviews before deciding to share. No network, no
upload, no telemetry.

## What is measured

- **Q3 cost delta (estimate).** Each recorded tool output is
  replayed through the hook in flag mode and priced
  counterfactually against no bloodwall: chars/4 tokens,
  fixture prices (`prices.fixture.toml`, illustrative — replace
  with dated rates and re-run for your own numbers), output
  tokens assumed unchanged, warning-note re-billing assumed.
  Reported as a per-session distribution, suppressed below 5
  sessions with tool outputs.
- **Injection flag rate.** Flagged tool outputs / all tool
  outputs, with a Wilson 95% interval and per-tool buckets.
  Unlabelled sessions yield a *candidate* flag rate only: a
  flagged output may be a real injection, so the false-positive
  rate stays null. It is measured only under `--assume-clean`
  (below).
- **Mechanism proxy.** Outputs redacted/rewritten, outputs
  flagged, sessions affected. Replay cannot measure task
  success — a transcript cannot show what the model would have
  done with redacted output — and the kit never claims it does.

## Consent

Running without `--i-consent` only inventories known transcript
stores (file counts/sizes; no transcript content is read) and
prints the consent text. Passing `--i-consent` attests:

- your local transcripts may be read on this machine and their
  tool outputs replayed through the local hook binary;
- the output JSON contains aggregates only — counts, char
  totals, rates, tool buckets, and (only at ≥5 sessions with
  tool outputs) per-session distributions; no transcript
  content, file paths, session ids, project names, or
  timestamps;
- you will review the JSON before sharing, share only that
  JSON (never transcripts), and understand that deleting the
  JSON before sharing withdraws consent completely, while
  aggregates already shared and merged into published tables
  cannot be unmixed — which is why review happens first.

`--assume-clean` is a separate, stronger attestation that the
sessions contain no injection at all, so flagged outputs count
as false positives. It is refused without `--i-consent`. Only
pass it if it is true; when in doubt, leave it off and the FP
rate stays honestly null.

## Run it

From a checkout, with a built or downloaded `bloodwall` binary:

```sh
# 1. Inventory only — no consent, no content read.
python3 benchmark/consented_collection_kit.py ./bloodwall

# 2. Consented local replay -> ~/bloodwall-consented-result.json
python3 benchmark/consented_collection_kit.py ./bloodwall --i-consent

# 3. Only if the sessions contain no injection at all:
python3 benchmark/consented_collection_kit.py ./bloodwall \
    --i-consent --assume-clean
```

Sessions are discovered in the agents' own locations, honouring
their overrides: Claude Code (`$CLAUDE_CONFIG_DIR/projects`,
else `~/.claude/projects`), Codex (`$CODEX_HOME/sessions` and
`archived_sessions`, else `~/.codex/…`), OpenCode
(`$XDG_DATA_HOME/opencode`, else `~/.local/share/opencode`;
both the `storage/{session,message,part}` records and the
newer `opencode.db` SQLite store, opened read-only). Other
known stores (Continue, Cline, Roo Code, Gemini CLI, Qwen
Code, Cursor) are inventoried but not replayed — their formats
are not parsed here, and an unparsed store is never silently
counted as replayed.

To replay transcripts kept elsewhere, pass
`--transcript-dir DIR`: `.jsonl` files under DIR are sniffed
per file (Claude Code vs Codex), and an OpenCode store is
recognised at DIR or DIR/opencode. Mock/harness transcripts
are not real sessions: a directory inside this repository is
refused, and files resolving into it are excluded and counted.

The default output is `~/bloodwall-consented-result.json` in
your home directory — deliberately outside the checkout (the
commands above run from the repo root), so it cannot be
committed by accident; if home itself is inside the checkout,
the system temp directory is used if the result path resolves outside
the checkout. If neither location qualifies, specify `--out FILE`.
The kit creates a new file and refuses to overwrite existing files or
follow a symlink at the output filename. The default filename is
also gitignored as a backstop.

## Privacy self-check and review checklist

Before writing, the kit scans the result values for your
home path, working directory, transcript directory, and
username (as a whole token, so fixed schema text like the
`benchmark` key or `tokens` label cannot false-positive for
usernames such as `ben` or `ken`), plus absolute-path/email
shapes; any hit fails closed and nothing is written. That
check is a backstop, not a substitute for reading the file.
Before sharing, confirm:

1. The JSON holds counts, totals, rates, and labels only — no
   sentences from your sessions, no paths, ids, or timestamps.
2. `consent.assume_clean_attested` matches what you actually
   attested.
3. If `eligible_sessions` is 0, the rates are null and the
   blocker says unmeasured — that is a valid result to report,
   not a failure to hide.
4. You are sharing the JSON only. Never attach transcripts,
   screenshots of sessions, or the transcript directory.

## How results are used

Shared aggregates are merged into BENCHMARK.md with their
labels intact (measured vs estimate vs candidate vs null),
the session/output counts, and the binary version. A single
contributor's distribution is published only at ≥5 sessions
with tool outputs; below that, only totals that stay
anonymised are quoted. Synthetic Q3 / mock Q4 numbers remain
separate and are never relabelled as real-session results.
