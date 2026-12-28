# Re-audit 3 of 5 — bloodwall v0.2.0 + unreleased main (2026-12-28)

Third of five full re-audit repetitions. Angle: regression of
re-audit 1-2 fixes with neighbouring variants, plus the longest
untouched surfaces — report accounting, scan completeness versus
the secret catalog, OpenCode setup presets, doctor, state
lock/rotation, benchmark honesty, pathological performance per
command, docs/site truth. Skills: `adversarial_cli_audit`,
`codebase_audit_coverage`, `agent_security_firewall`. Three
parallel read-only lanes plus coordinator probes; two fix lanes
by file ownership. Every finding was reproduced before fixing,
synthetic fixtures only. Version unchanged; `proto/` untouched.
Binary 833,152 bytes at start, 944,264 after fixes
(`BLOOD_CPU=generic`).

Probe incident, recorded plainly: one lane probed
`setup --config /dev/null` as root and the old binary replaced
the device node with a regular file. The device could not be
recreated from inside the VM (mknod denied); an empty regular
file mode 666 stands in until ops recreates the VM. That probe
is finding RA3-H4 below, and no later probe touched a real
device path.

## Coverage map

| Surface | How |
|---|---|
| regression RA1/RA2 | neighbouring variants of every fixed class: shell indirection, env dump, JSON-quoted generic, split/encoded/homoglyph/rot13/reversed, attached secrets, cookie/header, webhook, loop fingerprint, credential paths |
| report | dedupe/synthetic/cache-split, hostile prices.toml, --days edges, JSON validity, non-UTF8 files, 100k-line scaling |
| scan | catalog parity with redact (30 shapes), split secret beside plain secret, evidence leakage, pin spelling |
| setup/doctor/init | OpenCode V1/V2 collision, base-url IPv6/metadata, env-var names, doctor false-healthy, fail_closed, relative hook command, backup collision, non-regular config |
| state | concurrent append (50 processes, 0 malformed), rotation, modes, lock behaviour |
| performance | pathological 1 MiB hook inputs, scan 5 MiB line, report 100k lines, duplicate-key config |
| docs/benchmark | README/site/llms/CHANGELOG claims vs binary, corpus freeze, script timeouts/temp/metric labels, demo isolation |

Non-coverage: macOS/Windows runtime (CI is the proof path),
Claude Code versions other than 2.1.358, oversize 64 MiB exact
boundary re-probe, pin mode-only change and deleted-file pins,
scan FIFO/device paths (deliberately, after the incident),
injection quarantine (not built), cost/task-success benchmarks,
SUPERTOKEN `st-` shape (unverified).

## Findings and status

Critical/high, fixed:

- **RA3-H1** `init` adopted `./bloodwall` from the caller's cwd
  as a relative hook command, so the hook would execute
  whatever executable named bloodwall sat in each future
  session's directory. Commands are absolutized at init;
  doctor flags a relative command as a problem.
- **RA3-H2** Doctor false-healthy: matcher `Bash` only,
  `disableAllHooks: true`, and `async: true` all reported
  healthy. Matcher token coverage, disableAllHooks, async,
  once, and timeout are now problems; config weakening
  (loop limit 0, broad allow_paths, warn percent over 100)
  is flagged, and a comment mentioning disable_tier_a no
  longer false-alarms.
- **RA3-H3** `fail_closed = true` was parsed and did nothing.
  Malformed payloads now block (exit 2), known-event bad
  input denies, unknown PostToolUse shapes are withheld.
- **RA3-H4** Setup/init `--config` to a non-regular file
  (device/FIFO) replaced the node via rename, exit 0.
  Non-regular targets are refused before any write.
- **RA3-H5** Shell variable concatenation read `.env` with
  total ALLOW (`x=.e; y=nv; cat $x$y`, `cat ${x}nv`).
  Candidate resolution now substitutes and concatenates.
- **RA3-H6** Env-dump variants ALLOW: `env > file`, bare
  `export`/`declare`/`typeset`, `compgen`, `fc -l`, awk
  ENVIRON, ruby/perl ENV, `echo $API_KEY`. All ask now;
  `$HOME`/`$PATH` stay allowed.
- **RA3-H7** JSON-quoted generic secrets leaked with tab or
  newline around the colon. Whitespace (real and escaped)
  is skipped; access-key/encryption_key/master_key names
  added; `session_id` deliberately readable (cursor class).
- **RA3-H8** Report dedupe was O(n²): 100k transcript
  messages took 18-22 s. Hash-table dedupe: 338 ms, same
  totals.

Medium, fixed:

- **RA3-M1** Backup names collided within one second; two
  setups destroyed the original config backup. Uniquifier
  added, existence-checked.
- **RA3-M2** OpenCode provider-id collision silently replaced
  an existing entry including plaintext apiKey and models.
  Foreign entries now refuse; own entries update; identical
  setup stays idempotent.
- **RA3-M3** Base-url metadata in IPv6 hex/expanded form
  (`[0:…:ffff:a9fe:a9fe]`, `[fd00:…:254]`) passed. IPv6 is
  parsed and classified; bad octets, percent hosts,
  traversal, query, and fragment refused; expanded loopback
  accepted.
- **RA3-M4** `--env-var PATH` (and HOME, LD_PRELOAD,
  provider credential names) wrote `{env:PATH}` as the
  apiKey reference. Denylist plus secret-pattern refusal.
- **RA3-M5** Spaced comment/separator splits leaked
  (`frag # frag`, `, \ = - _ / :` separators, double-quote
  concat, soft-hyphen/bidi inside a secret), contradicting
  the re-audit 2 changelog claim. All redact when a
  specific kind trips; a generic-only hit no longer stops
  the variant search and leaks the second fragment.
- **RA3-M6** Cookie spacing forms, Cookie2/Set-Cookie2,
  Proxy-Authorization Basic, X-Session-Id, and Digest
  response leaked. Per-pair redaction now; theme/lang/tz
  and analytics pairs stay readable.
- **RA3-M7** Webhook forms beyond basic Slack/Discord
  leaked: Discord API v9/v10, Slack workflows/triggers,
  Teams, Zapier, Make, IFTTT, Mattermost, webhook.site.
  Covered; documented placeholders stay readable.
- **RA3-M8** Whole-secret unicode escapes (`\u0073\u006b…`)
  and hex-with-separators encoded blobs leaked. Both
  redact when the decoded form trips a specific kind.
- **RA3-M9** Report honesty: `--days` huge wrapped or
  produced a non-padded year and silently emptied the
  report (now clamped/refused); incomplete price rows
  priced missing classes at 0 labelled measured (now
  warning plus cost unknown); prefix-matched and duplicate
  price keys warned; `redact_kinds` broke `--json` when a
  kind contained quotes (now escaped).
- **RA3-M10** Scan missed a split secret when a plain secret
  shared the file (early return). Scan peels up to 8
  redaction passes; evidence does not leak fragments.
- **RA3-M11** Generic env assignment swallowed following
  text (`API_KEY=<v> done` lost `done`). Only the value is
  replaced now.
- **RA3-M12** Docs claimed unreleased re-audit behaviour as
  v0.2.0, contradicted themselves on Windows and Tier A,
  and the README example used a placeholder that is never
  redacted. Status, FAQ, example, and checksum command
  corrected across README, site, llms.txt, CHANGELOG.
- **RA3-M13** Benchmark script: no subprocess timeout, leaked
  temp dirs, non-atomic results write, absolute local path
  in results.json, mislabelled FP metric, no corpus hash.
  All fixed; corpus SHA-256 recorded; re-run published in
  BENCHMARK.md including the latency increase from added
  evasion coverage.
- **RA3-M14** Setup manual/no-args created state while
  claiming nothing was written; dual-schema configs and
  named-preset foreign base-url now refuse or warn loudly.
  State files tightened to owner-only modes.

Held under probe: attached secrets, loop fingerprint
canonicalization (including no over-merge), catalog parity
scan vs redact on 30 shapes, evidence non-leakage, dedupe
across files, synthetic skip, rounding half-up, concurrent
event append, demo transcript isolation, canonical/OG URLs.

## Evidence

- `blood test` 81/81 (67 before, +14 regression tests),
  `blood check` ok, `blood lint` advice only.
- Real Claude Code 2.1.358 mock harness 5/5 PASS.
- Corpus-v1 re-run: recall A/B/C 1.0, 0 false positives;
  PostToolUse 256 KiB p50 16.36 / p95 18.18 ms, PreToolUse
  p50 16.91 / p95 19.72 ms, scan 50 files p50 10.77 ms
  (one run, shared VM). Latency up from re-audit 2's
  13.95/15.08 ms; published, not hidden.
- Report 100k messages: 18-22 s before, 338 ms after.
- Pathological hook probes at 1 MiB: 23-79 ms, no crash,
  no leak, stderr empty. Scan 5 MiB single line 411 ms.
- `demo.sh` exit 0 end to end.

## Residuals carried to repetition 4

- Injection quarantine not built; repo description still
  says "injection quarantine" (maintainer edit).
- SUPERTOKEN `st-` keys not redacted: shape unverified.
- Rot13/reversed combined with a generic hit in one payload
  can still leak the transformed form; encoded detection
  bounded (scan peel 8 passes); split-across-variables,
  encrypted, image-hidden secrets pass.
- Session state files are never cleaned up; no retention
  policy decided.
- Budget cap counts tokens, not USD; report day is UTC.
- Cost-delta and task-success benchmarks unmeasured; demo
  video absent; scan heuristic recall unbenchmarked.
- Non-UTF8 transcript/events/prices files are skipped
  silently in report; cache-split with explicit zero total
  is inconsistent; garbage-suffixed JSON lines can count.
- Oversized placeholder for unknown tools is a plain string;
  a runtime ignoring the shape mismatch could still leak
  that specific path.
- `/dev/null` on the audit VM is a regular-file stand-in
  until ops recreates it; not a repo issue.
