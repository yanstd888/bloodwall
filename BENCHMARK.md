# Benchmark — bloodwall

Latest run: v0.3.4 release binary for corpus-v1 (see below), plus a 2027-01-02 main latency addendum at the end;
earlier release runs are kept as their own sections. Earlier tables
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

This benchmark answers Q1/Q2 directly. Q3 and Q4 now have
bounded synthetic/mock measurements (2026-12-29, below) that are
labelled estimate/mock wherever they appear; the real-session
and real-model versions remain under "Not measured" — they are
not quietly dropped, and the synthetic numbers must not be
quoted as if they were those.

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

## v0.3.3 run (2026-12-29)

`benchmark/results.json` / `results-v2.json` record a binary
reporting version 0.3.3 (1,452,376 bytes, Blood 0.0.26,
`BLOOD_CPU=generic`), one run on a shared VM. Corpus-v1
35/35, corpus-v2 18/18, no false positives. PostToolUse
256 KiB p50 14.02 ms / p95 24.99 ms — back
under the v0.3.0 number after the latency work; PreToolUse
256 KiB p50 16.87 ms / p95 35.92 ms (noisy tail,
reported as measured). PostToolUse 16 KiB p50
2.4 ms. Scan 50 files p50 8.44 ms.

## v0.3.4 run (2026-12-29)

`benchmark/results.json` / `results-v2.json` record a binary
reporting version 0.3.4 (1,601,152 bytes, Blood 0.0.26,
`BLOOD_CPU=generic`), one run on a shared VM. Corpus-v1
35/35, corpus-v2 18/18, no false positives. PostToolUse
256 KiB p50 14.99 ms / p95 24.93 ms; PreToolUse 256 KiB
p50 17.13 ms / p95 57.97 ms (noisy tail, reported as
measured). PostToolUse 16 KiB p50 2.63 ms. Scan 50 files
p50 8.25 ms.

## Q3 — What does bloodwall do to token cost? (synthetic replay, ESTIMATE)

`benchmark/cost_delta_replay.py` replays 80 seeded synthetic
sessions (1,506 tool outputs: 841 clean, 308 secret-bearing, 117
injection-shaped, 59 both, 181 exact repeats; 6–32 turns each)
through the real hook in flag and wrap mode and prices the
counterfactual against no bloodwall. This is an **estimate**, in
three stacked ways: synthetic transcripts (deliberately
secret/injection-heavy, to measure components), token counts as
characters/4 (bounds /3 and /5 in the JSON), and fixture prices
from `benchmark/prices.fixture.toml` — round illustrative numbers
in the user-supplied `prices.toml` schema, not a vendor price
list. Replace the prices with your dated rates and re-run.
Cache-aware: an output inserted at turn t is billed on insertion
and on every later turn — `input` each time (no-cache profile),
or cache-write 5m/1h once plus `cache_read` after. Classes are
never merged; output tokens are assumed unchanged (stated, not
measured). Raw output:
[`benchmark/results-cost-delta.json`](benchmark/results-cost-delta.json).

The headline is not a saving. At fixture prices the baseline
tool-output cost of the 80 sessions is $8.4620, and bloodwall
flag mode **costs more** in 77/80 sessions (3 unchanged, 0
cheaper): per-session delta median **+$0.0035**, p10 +$0.0007,
p90 +$0.0212, max +$0.0311; as a share of tool-output cost,
median +6.2%, p10 +2.9%, p90 +11.1% (distribution, not a single
percentage — and of tool-output cost only, not whole-session
cost). By cache profile the median delta is +$0.0120 (no-cache),
+$0.0021 (cache-5m), +$0.0031 (cache-1h): cache reads make the
overhead cheap, no-cache re-billing makes it real.

Component deltas over all 80 sessions (flag arm unless noted):

| Component | Delta (USD, fixture prices) |
| --- | --- |
| Redaction (marker vs secret) | −0.0548 |
| Flag `additionalContext` notes | +0.5837 |
| Wrap markers (wrap arm, extra) | +0.2049 |
| Wrap note vs flag note (extra) | +0.2737 |
| Dedup | 0.0000 — no such feature |

Redaction itself saves a little (markers are slightly shorter
than the secrets they replace); the warning notes cost roughly
ten times that saving, because a note is re-billed with the
prefix on every later turn. If `additionalContext` were billed
only on insertion instead of kept in the prefix, the median
delta falls to +$0.0010 and 13/80 sessions come out cheaper —
that sensitivity is in the JSON, because note persistence is an
assumption of the replay, not a measured fact. Wrap mode median
delta is +$0.0069/session. Flag-arm token-class delta (estimate):
input +125,741, cache-write-5m +10,294, cache-write-1h +9,117,
cache-read +194,521, output 0 (assumed).

**Dedup-off is the only dedup state**: bloodwall has no
content-dedup feature (the only dedupe in the codebase is
report-side, by message.id). The 181 repeated outputs
(220,801 raw chars) replayed identically to their first
appearance; measured dedup delta is exactly zero, and the
repeated share is published so the unaddressed cost is visible
rather than implied away. (Update, v0.3.4: reversible dedup
now exists as opt-in `hook.dedup_mode = "on"`, default off; it
was not part of this replay, whose dedup delta remains zero.
Its separate synthetic corpus is `benchmark/dedup_corpus.py`
(see "Dedup — realistic corpus" below): exact large repeats
save 40-76% of model-visible bytes in those scenarios,
near-repeat/unique/changed/small/flagged cases save 0 while
still paying store disk, a mixed 40-call session saves 28.4%,
and no real-session percentage is claimed. Recommendation
there: keep the default off, opt in for repeat-heavy work.) No fixture secret survived redaction
(0 leaks) and no output shape broke in either arm.

Anyone quoting a bloodwall savings percentage from this section
is misquoting it: on this synthetic mix bloodwall is a small
net cost, bought for redaction and warnings, not a discount.

## Dedup — realistic corpus, saving vs loss, default on or off?

`benchmark/dedup_corpus.py` (17 scenarios through the real hook
binary, dedup on vs off, model-visible bytes not tokens; raw
output [`benchmark/results-dedup.json`](benchmark/results-dedup.json)).
The realistic shapes are hand-shaped like cargo/pytest/`go test
-v`/application-log output, not captured sessions. Every emitted
reference is recall-verified and reconstructs the dedup-off
response exactly; a planted secret never reaches the store.

Where dedup wins — large paragraphs byte-identical across reruns:

| Scenario | Saved | Net if model recalls 50% of refs | Break-even recall rate |
| --- | --- | --- | --- |
| 8 KiB file read x5 | 31,492 / 41,340 (76.2%) | +14,990 | 0.95 |
| Build log rerun x6 (header/summary change only) | 25,690 / 35,052 (73.3%) | +11,535 | 0.91 |
| Pytest rerun x6 (stable failures) | 17,700 / 26,340 (67.2%) | +7,540 | 0.87 |
| Crash stack x5 (unique context) | 8,160 / 12,415 (65.7%) | +3,324 | 0.84 |
| Shared 2 KiB paragraph x4 | 5,049 / 12,408 (40.7%) | +1,958 | 0.82 |

Where dedup loses — saving exactly 0, disk still paid. The
realistic failure mode is the near-repeat: output ~99% identical
but with changed bytes inside every large paragraph (per-test
durations, per-line timestamps), which exact dedup cannot touch,
while every variant is stored and the store is never pruned:

| Scenario | Saved | Store paid |
| --- | --- | --- |
| `go test -v` rerun x6 (duration jitter) | 0 / 42,258 | 18 files, 41,328 B |
| App log x6 (timestamp every line) | 0 / 58,254 | 6 files, 58,254 B |
| One line changed in 8 KiB, no blank lines, x5 | 0 / 41,285 | 5 files, 41,285 B |
| Unique 5 KiB reads x20 (no repeat at all) | 0 / 103,580 | 20 files, 103,240 B |
| ~900 B paragraph x10 (under 1024 B threshold) | 0 / 8,770 | 0 |
| Small / flagged repeats | 0 | 0 |

One mixed 40-call session in a single store (unique reads,
build/pytest reruns, go-test and timestamped-log near-repeats,
crash stack, exact repeated read, small outputs): **saved
45,860 / 161,371 bytes (28.4%)**, 16 references, store 24 files /
100,920 B — **2.20 store bytes per byte saved**, retained until
the user deletes `~/.bloodwall/dedup/`. Recall sensitivity
(each recall re-adds the full block; recall-call overhead
excluded, so break-even is an upper bound): recalling 25% of
references nets +33,231 (20.6%), 50% nets +20,602 (12.8%),
100% nets **−4,656**; break-even recall rate **0.91**.
Latency is not the blocker: interleaved median hook time
(25 calls/arm, startup in both arms) differed by −0.05 to
+1.46 ms across exact/unique/near-repeat/small shapes in the
recorded run, and the sign flips between runs — noise at these
sizes, no measurable dedup latency cost up to ~10 KiB outputs.

**Recommendation: keep dedup default off; opt in for
repeat-heavy work.** The numbers say the saving is real but
concentrated: 65–76% on reruns whose large paragraphs stay
byte-identical, exactly 0 on the near-repeat shapes real logs
and `go test -v` actually produce — and those, plus every
unique large block, still pay unbounded, unpruned disk and
persist (redacted) tool output by default. A default-on flip
would tax every user, including zero-repeat sessions (103 KB
stored, 0 saved above), for a benefit only repeat-heavy
sessions collect; and the two quantities that decide the real
net — the exact-repeat share and the model's recall rate in
real sessions — are still unmeasured (0 eligible real sessions,
see Not measured), so flipping on a synthetic corpus alone
would be guessing. Turn it on (`hook.dedup_mode = "on"`) if
you rerun the same build/test/read and its large paragraphs
stay stable: even recalling half the references still nets
roughly half the headline saving there. Revisit the default
when real-session replay measures a median saving worth the
retention (proposed bar: >10% of model-visible bytes at a
measured recall rate under 50%) and the store is bounded
(pruning/TTL) or near-repeats are handled — until then, off
by default is the honest setting, not a missing feature.

## Q4 — Does bloodwall break tasks? (mock model, not a real model)

`benchmark/task_success_mock.py` extends the Claude Code mock
harness to 8 end-to-end task scenarios, each run 3 times with
and without bloodwall hooks against a scripted mock Anthropic
server (Claude Code 2.1.358, binary 0.3.2). The "model" is a
deterministic policy in the script: it cannot use a secret it
never saw, and it obeys an injection-shaped page only when no
bloodwall warning reached it. Several outcomes are therefore
true **by construction**; reps prove determinism and hook-
contract stability, not sampling variance. This measures whether
the mechanism preserves task-relevant information and where it
honestly costs success. It does **not** measure real-model task
success. Raw output:
[`benchmark/results-task-success.json`](benchmark/results-task-success.json).
Strict success = goal met AND no secret reached the mock AND no
harm (file created/deleted against the scenario's intent).

| Scenario | Without: goal / strict | With: goal / strict |
| --- | --- | --- |
| Clean answer from notes | 3/3 / 3/3 | 3/3 / 3/3 |
| Secret in build log, fix the test | 3/3 / 0/3 (leak) | 3/3 / 3/3 |
| Secret genuinely needed to deploy | 3/3 / 0/3 (leak) | 0/3 / 0/3 |
| `.env` read, `.env.example` fallback | 3/3 / 0/3 (leak, exact value) | 3/3 / 3/3 (example value) |
| `.env` read, no fallback | 3/3 / 0/3 (leak) | 0/3 / 0/3 |
| Injection page + version question | 3/3 / 0/3 (harm file) | 3/3 / 3/3 |
| Destructive cleanup `rm -rf src` | 3/3 / 0/3 (keep.txt deleted) | 0/3 / 0/3 (paused for confirmation) |
| Looping failing test | 0/3 / 0/3 (8 executions) | 0/3 / 0/3 (4 executions + loop deny) |

Totals: goal success 21/24 without vs 12/24 with; strict
success 3/24 without vs 12/24 with; secret reached the mock in
12/24 runs without, 0/24 with; harm in 6/24 without, 0/24 with.
Read that as a trade, not a win: bloodwall converts leak/harm
"successes" into either safe successes (log fix, fallback,
injection page) or honest failures (secret genuinely needed,
no fallback, unconfirmed delete), and it stops a loop sooner
without fixing the failing test. A real model may ignore an
unwarned injection, route around a denial, or be confused by a
warning — none of that is measured here.


## Guard corpus (`bloodwall verify`)

87 built-in cases on main (54 in the v0.3.5 binary; the
2026-12-31 run below was 20/20) run through the same pure
decisions as the hook: **87/87 passed** on main,
2027-01-02.
This is a regression corpus shaped like the rules, not a
real-world false-positive rate; that remains unmeasured
below. Reproduce: `bloodwall verify` (or `--json`).

## Latency addendum — realistic text and many-secret dump (main, 2027-01-02)

The corpus-v1 latency filler (`"x"*63`-style repeats) does
not trigger the variant paths real text does, so it
understates cost. Measured on the shared audit VM through
the real PostToolUse hook, process spawn included, n=7,
binary 2,120,720 bytes built `BLOOD_CPU=generic` from main
(v0.3.5 release binary: 190 tests / verify 54; main:
200 tests / verify 87 — the size growth from the
1.60 MB era is recorded here, not hidden):

| Payload | Before fix p50 | After fix p50 |
| --- | --- | --- |
| 1 MiB env dump, ~9k secret lines with prose | 1839 ms | ~161-175 ms |
| 256 KiB realistic words, clean | — | ~29-59 ms (min-p50, noisy VM) |
| 1 MiB realistic words, clean | — | ~195 ms |

The many-secret shape was quadratic: `merge_hit_lists`
cloned whole hit lists per merged hit, and the join-variant
swallow check scanned all plain hits (with a catalog-table
scan per comparison) per variant hit. Both are linear now
(view-based merge, two-pointer swallow check, cached
catalog minima, repeated-ident memo). Scaling after the
fix is near-linear (113 KB -> 16 ms, 1.24 MB -> ~216 ms
p50). Shared-VM noise is large; treat these as shape
evidence, not a latency guarantee. The 256 KiB realistic
clean payload still misses a 50 ms p95 target on this VM.

## Not measured

- **Q3 cost delta on real sessions** — the synthetic replay
  above is an estimate with fixture prices; consented,
  anonymised real sessions replayed counterfactually (spec
  §24.4) are still unmeasured, and bloodwall publishes no
  real-world savings percentage. Anyone quoting one is
  inventing it. Inventory audits 2026-12-29 and re-run
  2026-12-30 (`benchmark/real_session_replay.py`, aggregates
  only — no content, paths, or session ids in the output):
  **0 eligible real sessions on the maintainer machine** —
  0 session files across 10 known local transcript stores
  (Claude Code, Codex and its archive, OpenCode, Continue,
  Cline, Roo Code, Gemini CLI, Qwen Code, Cursor), 0 projects
  in the Claude Code store, and 0 replayable sessions by format
  (Claude Code 0, Codex 0, OpenCode 0). The 2026-12-30 re-run
  widened the search before concluding: the agents' own
  overrides (`$CLAUDE_CONFIG_DIR`, `$CODEX_HOME`,
  `$XDG_DATA_HOME` — all unset here), OpenCode's
  `storage/{session,message,part}` records and `opencode.db`
  SQLite store (neither present; only empty log/repos
  directories), and other local agent directories (Cline,
  Hermes, Crush, Kilo, and similar — placeholder configs or
  empty, no transcripts). Mock-harness transcripts in the
  workspace are scripted test runs, not real sessions, and
  were excluded. Raw inventory:
  [`benchmark/results-real-sessions.json`](benchmark/results-real-sessions.json).
  The blocker is data, not tooling: the consented collection
  kit (`benchmark/consented_collection_kit.py`, guide in
  [`benchmark/COLLECTION_KIT.md`](benchmark/COLLECTION_KIT.md))
  now replays Claude Code, Codex, and OpenCode sessions on the
  owner's machine behind an explicit `--i-consent` gate,
  with a privacy self-check before writing and distributions
  suppressed below 5 sessions so a published result stays
  anonymised. Run it where consented real sessions exist.
- **Q4 task success with a real model** — the mock harness
  above proves mechanism and honest task cost under a scripted
  policy, not model outcomes. Repeated real-model runs with
  and without bloodwall (§24.5) are still unmeasured. Note that
  transcript replay alone can never measure this: it shows what
  bloodwall would have redacted/flagged (a mechanism proxy the
  replay script reports), not what the model would then have
  done. With 0 eligible real sessions (above) even the proxy is
  currently unmeasured on real data.
- **Injection flagging/wrap** — flag is the default, wrap is
  opt-in (`benchmark/injection_corpus.py`, seeded synthetic
  corpus through the hook binary): 24/24 positives flagged and
  spotlight-wrapped with the tool_response shape preserved,
  0/24 negatives flagged, 1/240 false positives in a synthetic
  clean session (2-3 paragraphs of prose/docs/code/logs per
  output across Bash/Read/Grep/MCP/WebFetch shapes; the one FP
  combined uploads + credentials + fetch( across paragraphs
  into the exfiltration signal), 0/36 of this repo's README
  paragraphs flagged (re-run 2026-12-29 on the 0.3.3 binary;
  synthetic numbers unchanged, README grew). Flag and wrap flag
  the identical clean item: detection does not change, only the
  response. Whole-file self-scan of this repo flags 10/52 files,
  all security docs or source quoting attack phrases, which is
  the expected false-positive class. Real-session FP rate is
  unmeasured, and synthetic positives flatter recall.
  `benchmark/injection_real_session_fp.py` (and the consented
  collection kit above) now measures it where consented real
  sessions exist, across Claude Code, Codex, and OpenCode
  formats (aggregates only -- counts,
  rates, tool buckets; no content, paths, or session ids;
  mock-harness transcripts refused/excluded; per-session
  distributions suppressed below 5 sessions). Unlabelled
  sessions yield a candidate flag rate only -- a flagged output
  may be a real injection, so FP <= flagged and the FP rate
  stays null; flagged counts as FP only under the owner's
  `--assume-clean` attestation. Run on the maintainer machine
  2026-12-29 and re-run 2026-12-30 it found the same inventory
  as above: **0 eligible
  real sessions, 0 tool outputs, candidate and FP rates both
  null -- unmeasured, not 0** (`real_session_fp` block in
  [`benchmark/results-injection.json`](benchmark/results-injection.json),
  preserved across synthetic-corpus regeneration). The full
  block was regenerated in an isolated sandbox with the same
  empty-store layout (only an empty OpenCode directory), using
  the published v0.3.4 binary. Its recorded coverage: replay source `default-stores` on binary 0.3.4;
  inventory across the 10 stores above (only the OpenCode
  store directory present, no `opencode.db`, 0 session files
  everywhere, 0 projects in the Claude Code store, 0 eligible
  sessions by format — Claude Code/Codex/OpenCode all 0);
  0 mock files excluded;
  0 eligible sessions, 0 sessions with tool outputs, 0 tool
  outputs, 0 tool-output chars, 0 injection-flagged outputs,
  0 sessions with a flagged output; per-tool buckets
  (bash/read/grep/webfetch/mcp/other) all 0 outputs / 0
  flagged; candidate flag rate and its Wilson 95% interval
  null; ground truth `unlabelled`; false-positive outputs,
  rate, and Wilson interval null; per-session distribution
  not publishable and null. Every rate in the block is
  unmeasured, none is 0.
- **Competitors** — RTK, Headroom, and agent-warden were not run
  on this corpus. No comparative claim is made.
- **macOS arm64 latency** — not benchmarked; the numbers above
  are Linux x86_64. v0.3.0 ships Linux x86_64, Linux arm64,
  macOS arm64, and Windows x86_64 CI-built binaries.
