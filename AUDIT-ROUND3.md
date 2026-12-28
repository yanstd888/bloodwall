# Audit round 3 — bloodwall (2026-12-28)

Final round of the three-round adversarial series, following
`adversarial_cli_audit`. Round 1 and 2 residuals were chased
first, then fresh surfaces: concurrency, structured fuzzing,
unwritable state, giant state files, and a full docs-versus-
behavior pass. Every finding was reproduced against the round-2
binary before fixing. Synthetic fixtures only; no secret value
appears in this report.

## Coverage walked

| Surface | How |
|---|---|
| Round 1–2 residuals | Line-split, base64/hex-encoded, invalid-UTF-8 payloads, symlink targets, 1 MiB latency — each probed before and after |
| Concurrency | 64 parallel PostToolUse hooks, 32 parallel PreToolUse, 8 parallel `init` on one settings file; events/session lines parsed after |
| Fuzz | 3,000 structured hook payloads (mutated tool names, shapes, commands, session IDs), 500 raw-byte payloads, 300 rounds of junk config/settings/pins across scan/doctor/report/init/remove |
| Unwritable state | `BLOODWALL_HOME` and config under `/proc` (unwritable even as root); hook deny/redact and init/doctor exit codes checked |
| Giant state | 6.6 MB events log, 200k-line session log, PreToolUse timing |
| Docs vs behavior | README, site, BENCHMARK, CHANGELOG claims re-checked against the binary; corpus-v1 benchmark re-run unchanged; public repo root listing inspected for internal files |
| Supply chain | MIT license present, version strings agree (0.1.0), no key-shaped literals in source/docs, `.gitignore` coverage of local files |

Non-coverage: macOS/Windows, real Claude Code versions other
than 2.1.358, disk-full (simulated only via unwritable paths),
system-clock manipulation (future timestamps were covered in
round 2; the clock itself was not moved), read-only HOME as a
non-root user (this VM runs as root, so `/proc` stood in).

## Findings

| ID | Severity | Finding | Status |
|---|---|---|---|
| BW3-01 | High | Line-split secret reached the model: `sk_live_…` broken across a newline (literal, CRLF, JSON-escaped `\n`, or literal `\n` text) was not redacted (round 1–2 residual) | Fixed: token-internal line breaks are joined before scanning; wrapped prose keeps its breaks; test `bw3-01` |
| BW3-02 | High | Base64/hex-encoded secret blob passed untouched (round 1–2 residual) | Fixed: bounded decode (32–8192 chars); blob redacted whole only when the decoded text is mostly printable and itself trips the scanner, so checksums and lockfile hashes stay clean; test `bw3-02` |
| BW3-03 | High | One invalid-UTF-8 byte in tool output failed the whole hook payload open, secret included | Fixed: lossy UTF-8 conversion (valid sequences whole, invalid bytes become spaces) plus a 16 MiB stdin cap; probe-verified |
| BW3-04 | High | Symlink to a credential file read freely: `notes.md -> .env` allowed by Read and by `cat notes.md`; `*.env` names (`real.env`) unclassified | Fixed: targets resolved with `Fs.resolve` for Read/Edit/Write and shell reader paths, `*.env` denied (assignment-shaped names excepted); probe-verified |
| BW3-05 | Medium | 1 MiB latency: word-shaped output median ~58–70 ms; dense base64 got slower after BW3-02 (~92 ms) before memoization | Fixed in part: zero-width fast path, slice copying, first-byte matcher dispatch, bounded identifier/blob scans, repeated-blob memo. 1 MiB medians now ~58 ms words, ~39 ms dense base64, ~41 ms single token. No 1 MiB target claimed |
| BW3-06 | Medium | Parallel `init` could duplicate hook entries (8 concurrent runs produced duplicated hooks in one probe); parallel hook appends were intact but unlocked | Fixed: advisory state lock serializes init/setup/scan; appends take a non-blocking lock. Re-probe: single Pre/Post entries, all event/session lines parse |
| BW3-07 | Low | `.gitignore` did not cover local working files (`STEP*-REPORT.md`, `PAGES-REPORT.md`, `pr-body*.md`, banner sources, `dist/` was covered); public root was verified clean, but one careless `git add .` would have published internals | Fixed: ignore rules added |
| BW3-08 | Low | Docs stale after rounds 1–2: site/README still said symlinks are lexical-only and quoted only the v0.1.0 latency loss | Fixed: README, site, and BENCHMARK updated with the audit-build run; v0.1.0 numbers kept as the release record |

Checked and held: 3,500 fuzz payloads with no crash, hang, or
secret leak (exit 0 throughout); 300 junk-state rounds with no
exit code outside 0/1/2; hook deny and redaction still work
with unwritable state; giant state PreToolUse answered in
~2 ms (rotation bounds replay); clean base64 prose and hex
checksums untouched; demo script runs end to end.

## Fix evidence

- `blood test` 55/55 (53 before + 2 regression tests),
  `blood check` ok, `blood lint` advice only (pre-existing
  `swappable_str_params` in state.blood), `blood build` ok,
  binary 716,288 bytes (`BLOOD_CPU=generic`).
- Probe suite re-run: 22/23 checks pass; the one failure is
  the read-only-HOME case running as root (chmod does not bind
  root), covered instead by the `/proc` unwritable variant,
  which passes.
- Real Claude Code 2.1.358 + mock harness: 5/5 PASS.
- Corpus-v1 benchmark re-run unchanged, now the published
  `benchmark/results.json`: recall A 12/12, B 18/18, C 5/5,
  0 false positives, PostToolUse 256 KiB p50 12.81 ms /
  p95 16.68 ms (v0.1.0: 57.74 / 105.19), PreToolUse 256 KiB
  p50 13.52 / p95 16.71, scan 50 files p50 6.98 ms. One run
  on a shared VM; the 50 ms p95 target was met in this run
  and is not claimed as guaranteed.

## Three rounds, summarized

Round 1 closed payload-shadowing, JSON-escape, project-config
relaxation, and shell-wrapper bypasses, and cut 256 KiB p50
from ~58–73 ms to ~16 ms. Round 2 closed setup input
validation, strict flags, duplicate-key settings, corrupt-pin
silent reset, report overflow, doctor false-healthy, and
zero-width splitting. Round 3 closed the remaining evasion
residuals (line-split, encoded blobs, invalid UTF-8, symlink
targets), the parallel-init race, and the docs/ignore drift,
and brought 256 KiB p95 to 16.68 ms on the frozen corpus.

## Residuals, stated plainly

- Injection quarantine is still not built; scan findings are
  heuristic and unbenchmarked. The GitHub repo description
  still says "injection quarantine" — that text lives outside
  the repo files and needs a maintainer edit.
- SUPERTOKEN `st-` keys are still not redacted (key shape
  unverified, not guessed).
- Encoded-blob detection is one level deep, 32–8192 chars,
  and needs a recognizable secret inside; double-encoding,
  reversed, or split-across-variables secrets still pass.
- Line-split joining only removes breaks inside a token;
  space-split or comment-split secrets still pass.
- Symlink resolution covers Read/Edit/Write and shell reader
  paths; interpreter inline code naming a symlink, and paths
  built at runtime, are ask-at-best.
- Grep/WebFetch shapes still fail open (no recorded fixture).
- Budget cap is tokens, not USD; report day boundary is UTC;
  loop fingerprints compare raw argument JSON.
- No macOS/Windows binary; cost-delta and task-success
  benchmarks still unmeasured; 1 MiB latency has no target.
- Identical-content distinct files reached only through
  symlinks scan once (round 2 residual, unchanged).
