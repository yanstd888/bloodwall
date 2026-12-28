# Benchmark — bloodwall

Latest run: Blood 0.0.26 toolchain check on main (see below);
the v0.3.2 release-binary run is kept as its own section. Earlier tables
are historical, including the v0.1.0 loss.

Measured 2026-12-28 on a shared Linux x86_64 VM (AMD EPYC 9D25,
4 vCPU), Blood 0.0.25, binary built with `BLOOD_CPU=generic`,
611,424 bytes. Corpus **corpus-v1**, seed 20261228, frozen for this
release. Reproduce with one command from a clean checkout:

```sh
BLOOD_CPU=generic blood build -o bloodwall
python3 benchmark/run_benchmark.py ./bloodwall
```

`BLOOD_CPU=generic` matters: it is the CPU floor the release
binaries use, and a native-CPU build would report latency the
shipped binary does not have on older machines.

Latest raw output: [`benchmark/results.json`](benchmark/results.json).
Fixture secrets are generated at runtime from split prefixes, so
the corpus is the generator plus seed; no key-shaped literal and
no real key exists in this repository. Rules were not tuned
against corpus-v1 after freezing.

This benchmark answers two of the four questions in the spec.
The other two are listed under "Not measured" — they are not
quietly dropped.

## Q2 — How exact is the redaction? (corpus-v1, synthetic)

One synthetic secret per payload, embedded in log text, sent
through the real `bloodwall hook` PostToolUse path. A catch means
the output was replaced, the secret value is absent, and the
redaction marker is present.

| Tier | Caught | Recall |
| --- | --- | --- |
| A — AI providers (12 fixtures) | 12/12 | 100% |
| B — dev/infra tokens (18 fixtures) | 18/18 | 100% |
| C — structural (5 fixtures) | 5/5 | 100% |

Precision: 14 negative fixtures (identifiers like `hf_model_name`,
publishable `pk_live_` examples, placeholders, git hashes,
checksums) produced **0 false positives**. 10,000 generated clean
log lines produced **0 flagged chunks** — 0 false positives per
10k clean lines on this corpus.

Honest scope: synthetic fixtures shaped like the rules they test
will flatter recall. Line-split and base64/hex-encoded secrets are now redacted
(audit round 3) but are not part of corpus-v1, so that recall
is unmeasured here; other obfuscation remains a known limit
in the README. Treat 100% as "the catalog does what it says
on its own shapes", not as a guarantee.

## Q1 — How fast is the hook? (end to end, process spawn included)

200 warm calls per bucket. Two full runs were made; this VM is
shared, so p95/p99 carry neighbour noise (the same bucket's p95
moved between 2.3 ms and 58 ms across runs at 16 KiB PreToolUse,
while p50 stayed near 2–4 ms). Both runs are reported; neither
was cherry-picked.

Run 2 (v0.1.0 record; `results.json` now holds the v0.3.2 run):

| Bucket | p50 | p95 | p99 |
| --- | --- | --- | --- |
| PostToolUse 1 KiB | 1.56 ms | 3.55 ms | 15.89 ms |
| PreToolUse 1 KiB | 1.86 ms | 12.37 ms | 52.53 ms |
| PostToolUse 16 KiB | 3.81 ms | 66.92 ms | 71.38 ms |
| PreToolUse 16 KiB | 3.26 ms | 58.25 ms | 71.24 ms |
| PostToolUse 256 KiB | 57.74 ms | 105.19 ms | 186.66 ms |
| PreToolUse 256 KiB | 12.83 ms | 74.01 ms | 93.38 ms |

Run 1, same script and corpus: PostToolUse p50 1.58 / 2.72 /
72.71 ms and p95 3.61 / 3.57 / 108.08 ms at 1 / 16 / 256 KiB;
PreToolUse p50 1.94 / 1.96 / 11.82 ms, p95 42.65 / 2.30 /
78.06 ms.

What this means, without varnish:

- Typical (p50) hook cost is about **2–4 ms** for ordinary
  payloads up to 16 KiB. You will not feel it.
- The release target "warm p95 under 50 ms up to 256 KiB" is
  **not met** on this machine: PostToolUse at 256 KiB runs
  p50 ≈ 58–73 ms, p95 ≈ 105–108 ms in both runs. Large tool
  output is where bloodwall is slow, and that is a v0.2
  optimisation target, not a rounding error.
- Cold-ish first call with a fresh state directory (16 KiB,
  n=20): p50 2.38 ms, p95 4.23 ms in run 2 (run 1 p95 was
  55.52 ms under neighbour load).
- `scan` over a 50-file fixture directory: p50 6.65 ms,
  p95 7.62 ms (n=50, run 2).

## Audit-round re-run (post-v0.1.0, 2026-12-28)

After three adversarial audit rounds the same corpus-v1 script
was re-run unchanged against the audit build (716,288 bytes,
`BLOOD_CPU=generic`, same shared VM). The v0.1.0 numbers above
are kept as the release record; `benchmark/results.json` holds
the v0.3.2 run (section below), not this table.

| Bucket | p50 | p95 | p99 |
| --- | --- | --- | --- |
| PostToolUse 1 KiB | 1.57 ms | 2.09 ms | 3.41 ms |
| PreToolUse 1 KiB | 1.62 ms | 2.73 ms | 7.87 ms |
| PostToolUse 16 KiB | 2.32 ms | 3.26 ms | 4.79 ms |
| PreToolUse 16 KiB | 2.39 ms | 3.04 ms | 3.86 ms |
| PostToolUse 256 KiB | 12.81 ms | 16.68 ms | 23.08 ms |
| PreToolUse 256 KiB | 13.52 ms | 16.71 ms | 21.17 ms |

Recall stayed A 12/12, B 18/18, C 5/5 with 0 false positives
(14 negatives, 10k clean lines). Scan 50 files: p50 6.98 ms,
p95 13.97 ms. The 50 ms p95 target at 256 KiB was met in this
run; it is one run on a shared VM, so it is reported, not
guaranteed. A separate 1 MiB probe (not corpus-v1) measured
median about 58 ms for word-shaped output and about 39 ms for
dense base64; no 1 MiB target is claimed.

## Re-audit 3 re-run (unreleased main, 2026-12-28)

Same corpus-v1, now with a recorded corpus SHA-256 in
`results.json` so generator changes are detectable. Build:
944,264 bytes, `BLOOD_CPU=generic`, same shared VM, one run.
Recall A 12/12, B 18/18, C 5/5; 0 false positives (14
negatives, 10k clean lines, 0 flagged chunks).

| Bucket | p50 | p95 | p99 |
| --- | --- | --- | --- |
| PostToolUse 1 KiB | 1.63 ms | 2.72 ms | 3.47 ms |
| PreToolUse 1 KiB | 1.78 ms | 2.82 ms | 3.00 ms |
| PostToolUse 16 KiB | 2.50 ms | 3.56 ms | 3.95 ms |
| PreToolUse 16 KiB | 2.79 ms | 5.45 ms | 10.22 ms |
| PostToolUse 256 KiB | 16.36 ms | 18.18 ms | 26.23 ms |
| PreToolUse 256 KiB | 16.91 ms | 19.72 ms | 29.72 ms |

Scan 50 files p50 10.77 ms / p95 11.18 ms. Latency rose
versus the audit-round run above: re-audits 1-3 added
evasion coverage, and that cost is published, not hidden.
The 50 ms p95 target at 256 KiB still holds in this run.
Report over a synthetic 100k-message transcript: 338 ms
(was about 18-22 s before the re-audit 3 dedupe fix).

## Re-audit 4 re-run (unreleased main, 2026-12-28)

Same corpus-v1; methodology fixed first (unique session per
PreToolUse rep so the loop-deny path is not measured as
classification; catch requires exit 0, changed shape, probe
absent). Build: unreleased main, version `0.2.0+main`,
985,960 bytes, `BLOOD_CPU=generic`, same shared VM, one run.
These numbers describe that main build, not the downloadable
v0.2.0 binary. Provenance gap, stated plainly: this run's
`results.json` records corpus hash and binary size but not
the source commit; `run_benchmark.py` and `corpus_v2.py` now
record binary version and commit (when available) with every
run, so later numbers are traceable to a tree. Recall A 12/12, B 18/18, C 5/5; 0 false positives.
PostToolUse 256 KiB p50 16.44 ms / p95 23.52 ms; PreToolUse
256 KiB p50 17.21 / p95 20.45; scan 50 files p50 11.29 ms.
New corpus-v2 evasion set (`benchmark/corpus_v2.py`): 18/18 caught, 0 false positives
on 6 negatives. Corpus-v1 stays frozen as the release corpus.

## v0.3.0 release run (2026-12-28)

Same corpus-v1 and corpus-v2, re-run once each on the exact
v0.3.0 release binary (version `0.3.0`, 1,131,560 bytes,
`BLOOD_CPU=generic`, same shared VM). One run each; the
numbers are published as they came out, not the best of several.

The run recorded the binary version but no source commit.

Recall A 12/12, B 18/18, C 5/5 (35/35); 0 false positives
(14 negatives, 10k clean lines, 0 flagged chunks).
Corpus-v2 evasion set: 18/18 caught, 0 false positives on
6 negatives.

| Bucket | p50 | p95 | p99 |
| --- | --- | --- | --- |
| PostToolUse 1 KiB | 1.74 ms | 2.80 ms | 3.06 ms |
| PreToolUse 1 KiB | 2.03 ms | 3.74 ms | 4.98 ms |
| PostToolUse 16 KiB | 2.66 ms | 3.78 ms | 4.68 ms |
| PreToolUse 16 KiB | 3.08 ms | 6.04 ms | 8.43 ms |
| PostToolUse 256 KiB | 16.30 ms | 21.05 ms | 27.20 ms |
| PreToolUse 256 KiB | 20.92 ms | 48.37 ms | 123.79 ms |

Cold-ish first call, fresh state (16 KiB, n=20): p50
3.63 ms, p95 4.13 ms. Scan 50 files: p50 14.38 ms,
p95 21.08 ms — slower than the re-audit 4 run (11.29 ms),
published as measured. The 50 ms p95 target at 256 KiB
holds for PostToolUse in this run; PreToolUse p95 came in
at 48.37 ms with a noisy tail on the shared VM, reported,
not smoothed.

## v0.3.2 run (2026-12-28)

[`benchmark/results.json`](benchmark/results.json) and
[`benchmark/results-v2.json`](benchmark/results-v2.json) record
a binary reporting version 0.3.2 (1,240,664 bytes), corpus
hashes, and a null commit. The run was made locally on
2026-12-28 on the exact v0.3.2 release binary, one run on a
shared VM.
Corpus-v1 caught 35/35, with no false positives on 14 negatives
or flagged chunks in 10,000 clean lines. Corpus-v2 caught 18/18,
with no false positives on 6 negatives.

| Bucket (200 calls each) | p50 | p95 | p99 |
| --- | --- | --- | --- |
| PostToolUse 1 KiB | 1.95 ms | 3.18 ms | 4.44 ms |
| PreToolUse 1 KiB | 1.74 ms | 2.36 ms | 2.79 ms |
| PostToolUse 16 KiB | 3.58 ms | 4.55 ms | 4.94 ms |
| PreToolUse 16 KiB | 2.90 ms | 4.00 ms | 4.09 ms |
| PostToolUse 256 KiB | 31.02 ms | 34.08 ms | 53.65 ms |
| PreToolUse 256 KiB | 20.37 ms | 22.47 ms | 26.37 ms |

Cold PostToolUse (16 KiB, fresh state, n=20): p50 3.24 ms,
p95 4.07 ms. Scan of 50 files: p50 10.12 ms, p95 14.07 ms.

## Blood 0.0.26 toolchain run (2026-12-29, unreleased)

Same source as v0.3.2, rebuilt with Blood 0.0.26
(`BLOOD_CPU=generic`, 1,277,320 bytes) to verify the toolchain
upgrade. One run on the shared VM. Corpus-v1 caught 35/35 and
corpus-v2 18/18, no false positives. PostToolUse 256 KiB
p50 29.19 ms / p95 35.90 ms;
PreToolUse 256 KiB p50 20.49 ms. Scan of
50 files p50 10.03 ms. Raw output in
`benchmark/results.json` / `results-v2.json` now records this
run; the v0.3.2 numbers above are the release record.

## Not measured

- **Q3 cost delta** — needs consented, anonymised real sessions
  replayed counterfactually (spec §24.4). Corpus-v1 has none, so
  bloodwall publishes no savings percentage. Anyone quoting one
  for bloodwall is inventing it.
- **Q4 task success** — needs repeated model runs with and
  without bloodwall (§24.5). Not run yet. The Claude Code mock
  harness proves the hook mechanism, not task outcomes.
- **Injection flagging** — flag-only since Unreleased: synthetic
  corpus 6/6 positive flagged, 8/8 negative clean. Whole-file
  self-scan of this repo flags 10/52 files, all security docs or
  source quoting attack phrases, which is the expected false-
  positive class. Real-session FP rate is unmeasured.
- **Competitors** — RTK, Headroom, and agent-warden were not run
  on this corpus. No comparative claim is made.
- **macOS arm64 latency** — not benchmarked; the numbers above
  are Linux x86_64. v0.3.0 ships Linux x86_64, Linux arm64,
  macOS arm64, and Windows x86_64 CI-built binaries.
