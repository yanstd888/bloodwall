# Changelog

## v0.1.0 — 2026-12-28

First release. Ruleset version 1. Built with Blood 0.0.25;
Linux x86_64 binary (`BLOOD_CPU=generic`) with SHA-256 checksums.
No macOS binary in this release.

### What it does

- `bloodwall hook` — Claude Code PreToolUse guard (credential-file
  reads denied, destructive commands asked, runaway loops stopped,
  optional measured-token budget cap) and PostToolUse secret
  redaction in the exact tool-output shape, fail-open on anything
  unknown.
- Redaction catalog ruleset v1: AI-provider keys, dev/infra
  tokens, and structural cases (private-key blocks, JWTs,
  connection-string passwords, bearer headers, high-entropy env
  assignments). Publishable keys and plain identifiers are left
  alone.
- `bloodwall init [--project] [--remove]` — idempotent hook
  install into Claude Code settings with backup; foreign hooks
  untouched; invalid JSON refused.
- `bloodwall scan` — MCP config / `SKILL.md` / `AGENTS.md` /
  settings checks with severity findings and hash-pins;
  `pin-changed` is a high finding, `--accept-pins` is the explicit
  approval.
- `bloodwall report` — measured tokens per model and cache class
  from Claude Code transcripts, guard-event counts, cost only from
  a dated price table you supply.
- `bloodwall setup` — equal-footing opt-in presets (9RouterX
  local, SUPERTOKEN, other provider, manual); OpenCode V1/V2
  merge with `{env:...}` key references only.
- `bloodwall doctor` — read-only installation check.
- Benchmark corpus-v1 published with method and raw results,
  including the missed latency target at 256 KiB (see
  BENCHMARK.md).

### Known limitations

- Failed-tool output cannot be rewritten through the hook;
  PreToolUse is the main defense on that path.
- Injection detection is heuristic; hook quarantine is not built
  yet.
- SUPERTOKEN `st-` keys are not redacted: the exact key shape is
  unverified, so no pattern is guessed.
- Budget cap is in measured tokens, not USD. No price table is
  invented.
- No network code at all in this build: `--fetch-models` refuses
  honestly instead of fetching.
- Symlinks into credential paths are matched lexically, not
  resolved. Loop fingerprints compare raw argument JSON.
- `report --days` day boundaries are UTC and labeled as such.
- Grep/WebFetch output shapes are not replaced yet (no recorded
  real fixture), so they fail open.
- Cost-delta and task-success benchmarks are not measured yet;
  no savings claim is made.
