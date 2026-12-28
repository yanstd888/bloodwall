# Audit round 2 — bloodwall (2026-12-28)

Second adversarial round, following `adversarial_cli_audit`.
Every finding below was reproduced against the round-1 binary
before fixing, then fixed with a regression test and re-probed
against the rebuilt binary (30/30 probe checks pass). Synthetic
fixtures only; no secret value appears in this report.

## Coverage walked

Setup input validation, flag parsing on every command, duplicate
JSON keys in settings, corrupt pin state, report arithmetic and
price-table validation, transcript field extraction, doctor
schema checks, init/remove edge cases (symlinks, foreign hooks,
no-op remove), zero-width carriers in scan and hook, symlink
loops and binary files in scan, log growth.

Non-coverage: macOS/Windows, concurrency races on state
appends, disk-full, base64/line-split secrets (still residual),
invalid-UTF-8 hook payloads (still fail open), 1 MiB payload
latency beyond the corpus buckets.

## Findings

| ID | Severity | Finding | Status |
|---|---|---|---|
| BW2-01 | High | `setup --base-url` accepted `javascript:`/`file:`/`ftp:`, embedded credentials, newlines, shell metacharacters, and the cloud metadata host, then printed the URL raw into a shell export line; `--env-var` accepted broken names | Fixed: http(s) only, host required, credentials/shell chars/metadata hosts rejected, export line single-quoted, env var name validated, model ID charset validated; test `bw2-01` |
| BW2-02 | High | Unknown flags and missing values still had side effects (`init --bogus` installed hooks, `setup --preset` exited 0, `doctor extra` ignored) | Fixed: strict `validate_args` on init/setup/doctor/report before any side effect, usage error exit 2; test `bw2-02` |
| BW2-03 | High | Duplicate JSON keys in settings read first-wins here, last-wins in general parsers; doctor could report healthy on hooks Claude Code never loads | Fixed: duplicate top-level/hooks keys refused by init/remove, doctor reports the duplicate key; test `bw2-03` |
| BW2-04 | High | Corrupt or wrong-schema `pins.json` silently reset to empty, scan exit 0, rug-pull protection gone | Fixed: strict pin schema validation; scan exit 2 without overwriting, `--accept-pins` moves the corrupt file aside as explicit recovery, doctor flags it; test `bw2-04` |
| BW2-05 | High | `report` crashed with overflow (exit 101) on huge token/price values; negative and float token values silently truncated | Fixed: saturating arithmetic everywhere in report and budget accounting, strict integer fields reject negative/float/exponent; test `bw2-05` |
| BW2-06 | Medium | Price row without `effective_from` was used; negative amounts became 0; duplicate model+date silently overwrote | Fixed: rows need model + valid date, bad amounts and duplicates rejected with warnings surfaced in human and JSON output; test `bw2-06` |
| BW2-07 | Medium | Report field extraction was whitespace-sensitive, nested decoy fields shadowed real model/usage, broken and future timestamps entered the window | Fixed: fields read from the message/usage objects only, timestamps validated (calendar date, not future, cutoff enforced, broken counted); test `bw2-07` |
| BW2-08 | Medium | Doctor false-healthy: broken config, corrupt event lines, wrong pin schema, directory/non-executable hook binary, foreign command containing "bloodwall" counted as ours | Fixed: config schema check, per-line event JSON check, strict pins, `Fs.stat` kind+mode check, strict command recognition; tests `bw2-08` |
| BW2-09 | Medium | `init --remove` succeeded with config side effects when nothing was installed, deleted foreign entries containing the text "bloodwall", and replaced a symlinked settings file with a regular file silently | Fixed: no-op remove exits 1 with no writes, strict recognition preserves foreign entries, symlinked settings/config refused |
| BW2-10 | Medium | Zero-width-split instructions passed scan; zero-width-split secrets passed the hook (round 1 residual) | Fixed: zero-width normalization (literal and `\u200b`-escaped) before scan/redact; innocent zero-width text left byte-identical; tests `bw2-10` |
| BW2-11 | Medium | Scan followed symlink loops re-scanning the same file; a binary file containing a secret was unreadable (exit 2) instead of a finding | Fixed: symlinked directories never descended, dedupe by inode plus symlink content match, lossy binary read (UTF-8 preserved) with a `binary-file` finding and embedded-secret detection |

Also fixed from round 1 residuals: BOM-prefixed hook payloads
are accepted (zero-width/BOM normalization at the hook entry),
and event/session logs rotate at 5 MiB / 1 MiB keeping one
generation, so loop replay stays bounded.

## Residuals carried to round 3

- Line-split and base64-encoded secrets are still not redacted.
- Invalid-UTF-8 hook payloads still fail open with no output.
- Symlink targets in credential-path policy are still matched
  lexically (documented limit; scan/init/doctor now use
  `Fs.stat`, policy does not resolve targets).
- 1 MiB payloads remain slower than the 256 KiB bucket; no
  separate 1 MiB target is claimed.
- Identical-content distinct files reached only through
  symlinks scan once; the finding names the first path.

## Fix evidence

- `blood test` 53/53 (42 before + 11 regression tests),
  `blood check` ok, `blood lint` advice only (pre-existing
  `swappable_str_params`/`unused_needs` class, no warnings),
  `blood build` ok, binary 677,048 bytes.
- Runtime probe against the rebuilt binary: 30/30 checks pass,
  covering every finding above including no-side-effect flag
  errors, corrupt-pin refusal and `--accept-pins` recovery,
  symlink refusal, binary secret found once with no loop, and
  zero-width secret redacted in the hook.
- Real Claude Code 2.1.358 + mock harness: 5/5 PASS.
- Corpus-v1 benchmark re-run (published `results.json`
  restored unchanged afterwards): recall A/B/C 1.0, 0 false
  positives, PostToolUse 256 KiB p50 16.9 ms p95 18.8 ms,
  PreToolUse 256 KiB p50 11.1 ms p95 13.5 ms, scan 50 files
  p50 6.1 ms. One run on a shared VM; the 50 ms p95 target was
  met in this run and is still not claimed as guaranteed.
