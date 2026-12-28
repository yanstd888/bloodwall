# Re-audit 4 of 5 — bloodwall (2026-12-28)

Fourth full re-audit repetition after v0.2.0, critical/high
first. Every finding was reproduced against the current binary
before fixing, with synthetic fixtures only. Three audit lanes
ran in parallel (hook/redact/policy, report/state/install/
doctor/scan, demo/harness/docs/benchmark); lane A was stopped
by a safety classifier and its scope was covered directly.
Version stays 0.2.0 in `package.blood`; main builds report
`0.2.0+main` so they cannot be confused with release binaries.
`proto/` untouched.

## Coverage walked

Regressions and neighbours of re-audit 1-3 fixes; residuals
from REAUDIT-3 (rot13/reversed plus generic, non-UTF8 report
inputs, oversized unknown-tool placeholder, session retention
visibility); demo.sh, tests/harness, package caps, .gitignore,
SECURITY.md, site/README/llms number consistency, benchmark
methodology, corpus-v2 evasion expansion.

## High, fixed

- **RA4-H1** Scan pin rug-pull bypass: scanning `link.md ->
  t1.md` pinned the canonical target; retargeting the link to
  `t2.md` (or replacing it with a regular file) minted a fresh
  pin with no `pin-changed`. Pins now key both the canonical
  target and the as-scanned absolute path; either identity
  changing hash is a high finding. Verified end to end.
- **RA4-H2** Doctor false-healthy for neutered hooks: an `if`
  condition narrowing when the hook runs, sub-second timeouts
  (`0.001`, `1e-9`), a non-executable or FIFO PostToolUse
  binary, and a symlink to a non-executable file all reported
  healthy. All are problems now; test
  `reaudit4 doctor if timeout setup ours`.

## Medium, fixed

- **RA4-M1** Rot13/reversed secret plus a generic hit in one
  payload leaked the transformed form (re-audit 3 residual).
  Transform spans redact first, then the result is plain-scanned
  so both hits land; test `reaudit4 rot13 reversed with
  generic hit`.
- **RA4-M2** Report silently dropped whole non-UTF8 files
  (transcript, events, prices) with no warning. Lossy read
  now: valid lines counted, `file_warnings` in text and JSON.
  Rotated `events.jsonl.1` included instead of history
  silently shrinking.
- **RA4-M3** Garbage-suffixed/concatenated JSON lines counted
  as responses/events; cache split with explicit zero total
  did not warn. Lines are strict-JSON validated; split over
  total always warns; test `reaudit4 garbage lines and cache
  split zero`. Transcript inode aliases (symlink/hardlink)
  count once, `.JSONL` recognized, sessions counted by usage.
- **RA4-M4** Setup created the dual-schema config it later
  refused (forced `--schema` against an existing key). Now
  refused up front. A mimic entry with a different base URL or
  env var is a collision, not "ours"; updating our entry
  preserves user-added models.
- **RA4-M5** State appends followed planted symlinks and
  chmodded the target. Appends refuse non-regular files.
  Oversized event lines truncate instead of vanishing.
- **RA4-M6** Doctor reported non-UTF8 config/pins/events as
  "no file yet" and never checked prices.toml. Unreadable is
  a problem now, distinct from missing. Doctor names the
  session-log count (retention visibility; no pruning yet —
  std exposes no mtime, so no age policy is faked).
- **RA4-M7** Grandparent symlink writes went through; only
  the immediate parent was checked. Ancestor symlinks refuse
  init/setup writes (OS aliases /tmp, /var exempt).
- **RA4-M8** Init reported success for hooks that cannot run
  (`disableAllHooks`, nonexistent `--command`). Init warns in
  text and JSON. Oversized placeholder mirrors the unknown
  tool's response shape from the payload prefix.
- **RA4-M9** Scan pinned `CFG.JSON` invalid JSON as clean
  (case-sensitive extension) and hid its directory exclusions.
  Extensions are case-insensitive; coverage rule printed.
- **RA4-M10** Published latency numbers were the older,
  better audit-round run while BENCHMARK.md held the newer
  worse one. Numbers refreshed everywhere to the re-audit 4
  run (256 KiB PostToolUse p50 16.44 / p95 23.52 ms).
  BENCHMARK.md pointers to results.json corrected.
- **RA4-M11** Benchmark method flattered itself: PreToolUse
  reps measured the loop-deny path, catch criterion accepted
  any output containing "redacted". Unique session per rep;
  catch requires exit 0, changed shape, probe absent.
  Corpus-v2 evasion set added (`benchmark/corpus_v2.py`):
  18/18 caught, 0 false positives; corpus-v1 frozen.
- **RA4-M12** Harness hardcoded machine paths with assertion
  holes (leak check missed fixtures, additionalContext
  unasserted, ask passed on Claude's own permission text).
  Env overrides, all-fixture leak probes, assertions tightened,
  fixtures created not assumed. Demo asserts its outcomes and
  resolves the binary relative to the script. .gitignore gaps
  closed (harness secret fixture, archives, state dirs,
  PLATFORM-REPORT, anchored social-preview). SECURITY.md now
  states injection quarantine is not built. README example
  is reproducible as printed.

## Evidence

- `blood test` 84/84 (+3 regression tests), check ok, lint
  advice only (pre-existing class), generic build ok,
  binary 985,960 bytes, version `0.2.0+main`.
- Real Claude Code 2.1.358 mock harness 5/5 with tightened
  assertions. Demo exit 0 with assertions.
- Corpus-v1 re-run: recall 35/35, 0 false positives,
  PostToolUse 256 KiB p50 16.44 / p95 23.52 ms, scan 50
  files p50 11.29 ms (one shared-VM run, published in
  BENCHMARK.md and `benchmark/results.json`).
- Corpus-v2 evasion: 18/18, 0 false positives
  (`benchmark/results-v2.json`).
- Pin retarget repro now exits 1 with `pin-changed`.

## Residuals carried to repetition 5

- Injection quarantine not built; repo description still
  claims it (maintainer edit).
- SUPERTOKEN `st-` keys not redacted: shape unverified.
- Encoded detection bounded; split-across-variables,
  encrypted, image-hidden secrets pass.
- Session logs/pins/backups accumulate; doctor shows counts,
  no pruning policy (no mtime in std).
- Budget cap counts tokens, not USD; report day is UTC.
- Cost-delta and task-success benchmarks unmeasured; demo
  video absent; scan heuristic recall unbenchmarked.
- Duplicate JSON keys in transcript lines resolve last-wins
  without a counter; harness still needs a local Claude Code
  install (documented env overrides, not in CI).
