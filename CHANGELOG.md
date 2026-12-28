# Changelog

## Unreleased — re-audit 5 of 5 (2026-12-28)

Fifth and final full re-audit repetition ordered after
v0.2.0: regression variants of the re-audit 1-4 fixes plus
the public surfaces (README, site, llms.txt, demo, benchmark
provenance, release workflow) checked claim by claim against
the binary. Critical/high first; every finding reproduced
before fixing. Full report: `REAUDIT-5.md`. Everything below
is unreleased on main; the downloadable v0.2.0 binaries
predate re-audits 1-5 and main builds report `0.2.0+main`.

### Security fixes

- Shell policy: newline/CR are segment separators, so a
  multiline command can no longer hide a destructive or
  credential-reading line behind a benign first line.
  Compound/subshell/keyword forms, unresolved program names
  (`eval`, variable, command-substitution, ANSI-C, brace and
  glob programs), and attached interpreter inline code
  (`bash -c'…'`, `python3 -c'…'`, `node --eval=…`) are
  resolved and judged; heredoc bodies are code for
  interpreters and data for plain readers; download-to-shell
  hops through `tee` and process substitution, secret-bearing
  variable echoes, and more destructive forms (volume
  deletion, refspec deletion, `apply -destroy`, broadcast
  kill, comment-split SQL) ask or deny.
- `init` from a release-named binary pins that binary by
  absolute path; doctor treats a hook command that cannot be
  found on `PATH` as a problem, not healthy. Setup JSON is
  complete and valid for every preset, `--json` errors are
  JSON, setup requires an explicit `--target`, irrelevant
  and duplicate flags are refused, and `--flag=value` works.
- No home directory means no writes: commands fail clearly
  instead of writing to `/.claude` or a relative state dir.
  Corrupt state fails before writing. Per-command `--help`
  works. `init --remove` is idempotent. `--accept-pins`
  never pins a high-severity file on first scan. A scan that
  scanned nothing exits 1 instead of passing CI as clean.

### Release and docs truth

- Release workflow now asserts the built binary's own
  reported version equals the tag, not just `package.blood`.
  Version lives in two places that must be bumped together
  for a release: `package.blood` `version` and
  `src/main.blood` `VERSION` (dropping the `+main` suffix).
  Bumping only one now fails the release build instead of
  shipping a binary that misreports its version.
- Public status corrected everywhere to re-audit 1-5
  unreleased on main (README and llms.txt still said 1-3).
  The 16.44 / 23.52 ms latency figures are attributed at
  every point of use to the unreleased re-audit 4 main
  build, not the v0.2.0 binary. The README example now
  shows the actual `generic-secret` kind and
  `[bloodwall: redacted generic-secret]` marker.
- Install instructions verify the checksum per platform
  (Linux `sha256sum`, macOS `shasum -a 256`, Windows
  `Get-FileHash`), rename the download to `bloodwall` on
  `PATH` before `init` records it, and build/benchmark
  commands carry `BLOOD_CPU=generic`. Setup examples pass
  `--target` explicitly.
- Claims narrowed to what the binary does: fail-open is
  stated with its two exceptions (oversized payloads
  withheld, opt-in fail-closed), the site no longer lists
  a prompt-injection guard keyword (quarantine is not
  built), and SUPERTOKEN `st-` keys are described exactly
  (no dedicated pattern; generic assignments still caught).
  Behaviour that exists only on main is marked unreleased
  per item, and the site FAQ structured data now matches
  the visible FAQ.
- `demo.sh` asserts steps 3-5 (loop deny, clean scan with
  pin, report totals) and explains how to get a binary
  instead of dying with a bare 127. Benchmark scripts
  record binary version and source commit with each run.
  SECURITY.md states supported versions.

## Unreleased — re-audit 4 of 5 (2026-12-28)

Fourth of five full re-audit repetitions ordered after v0.2.0:
regressions of re-audit 1-3 fixes, remaining residuals, and the
surfaces that had gone longest untouched (demo, harness,
benchmark method, site numbers, .gitignore, SECURITY.md).
Critical/high first; every finding reproduced before fixing.
Full report: `REAUDIT-4.md`. Main builds now report version
`0.2.0+main` so they cannot be confused with the v0.2.0
release binaries.

### Security fixes

- Scan pin rug-pull bypass closed: retargeting a symlink (or
  replacing it with a regular file) at the same scanned path
  now reports `pin-changed`; pins key both the canonical
  target and the as-scanned path.
- Doctor no longer reports healthy when a hook carries an
  `if` condition, a sub-second timeout, a non-executable or
  FIFO PostToolUse binary, or a symlink to a non-executable
  file. Non-UTF8 config/events/pins/prices are problems, not
  "no file yet". Doctor names the session-log count.
- Rot13/reversed secrets combined with a generic hit in one
  payload redact both; neither hit discards the other.
- Report never silently drops non-UTF8 transcript/events/
  prices files: lossy read, valid lines counted, warning in
  text and JSON (`file_warnings`). Rotated `events.jsonl.1`
  is included. Garbage-suffixed or concatenated JSON lines
  count as broken. Cache split exceeding the total (including
  explicit zero) warns. Transcript inode aliases count once;
  `.JSONL` is recognized.
- Setup refuses a forced schema that would create the
  dual-key config it later rejects; an entry pointing at a
  different base URL or env var is a collision, not "ours";
  updating our entry preserves user-added models.
- State appends refuse planted symlinks/FIFOs instead of
  following and chmodding the target. Oversized event lines
  truncate instead of vanishing. Ancestor symlinks (not just
  the immediate parent) refuse init/setup writes. Init warns
  when settings disable hooks or the hook binary is missing
  or non-executable. Oversized placeholder mirrors the
  unknown tool's response shape.
- Scan recognizes `.JSON` case-insensitively and prints its
  directory coverage rule. Benchmark method fixed (unique
  session per PreToolUse rep; stricter catch criterion) and
  corpus-v2 evasion set added: 18/18 caught, 0 false
  positives. Published latency numbers refreshed to the
  re-audit 4 run (256 KiB PostToolUse p50 16.44 / p95
  23.52 ms), including where they rose.
- Demo asserts its outcomes; harness assertions cover every
  fixture and additionalContext; .gitignore covers harness
  fixtures, archives, and state dirs; SECURITY.md states
  injection quarantine is not built.

## Unreleased — re-audit 3 of 5 (2026-12-28)

Third of five full re-audit repetitions ordered after v0.2.0:
regression variants of re-audit 1-2 fixes, report accounting,
scan completeness, OpenCode setup, doctor, state, benchmark
honesty, docs truth. Critical/high first; every finding
reproduced before fixing. Full report: `REAUDIT-3.md`.

### Security fixes

- `init` no longer installs a relative `./bloodwall` hook
  command adopted from the caller's directory; commands are
  absolutized and doctor flags relative ones.
- Doctor no longer reports healthy with a Bash-only matcher,
  `disableAllHooks`, async hooks, or weakening config.
  `fail_closed = true` now actually blocks malformed
  payloads instead of being parsed and ignored.
- Setup/init refuse non-regular config targets (device,
  FIFO) instead of replacing the node. Backups cannot
  collide within one second. OpenCode provider collisions
  refuse instead of silently replacing an existing entry.
  Metadata base-urls in IPv6 hex form are refused, and
  `--env-var PATH`-style system names are rejected.
- Shell variable concatenation (`x=.e; y=nv; cat $x$y`) and
  env-dump variants (`env > file`, bare `export`, `compgen`,
  `echo $API_KEY`) are denied or asked. Keychain files deny.
- JSON generic secrets with tab/newline around the colon,
  spaced comment/separator splits, cookie spacing forms,
  Proxy-Authorization, Discord/Slack/Teams/Zapier/Make/
  IFTTT/Mattermost webhook forms, whole-secret unicode
  escapes, and hex-separated encoded blobs redact.
  `session_id` and documented webhook placeholders stay
  readable; generic values no longer swallow following text.
- Scan finds a split secret even when a plain secret shares
  the file. Report dedupe is hash-based (100k messages:
  about 20 s before, 0.34 s after), `--days` cannot wrap,
  incomplete price rows report cost unknown with a warning,
  and `--json` stays valid for hostile event kinds.
- State files are owner-only. Setup manual writes nothing
  and now creates no state either.
- Docs state plainly that re-audit fixes are unreleased on
  main and the v0.2.0 binaries predate them. Benchmark
  script records a corpus hash and the re-run numbers,
  including higher latency from wider evasion coverage.

## Unreleased — re-audit 2 of 5 (2026-12-28)

Second of five full re-audit repetitions ordered after v0.2.0.
Critical/high first; every finding reproduced before fixing.
Full report: `REAUDIT-2.md`.

### Security fixes

- Oversized hook payloads no longer fail open: the stdin cap is
  64 MiB (scanned normally) and anything larger is withheld
  behind a placeholder instead of passing through unscanned.
  Padding a tool result past the old 16 MiB cap used to cancel
  redaction entirely.
- `scan` no longer crashes on long Unicode evidence lines, and
  pin ids use canonical paths, so scanning the same file under
  a different path spelling cannot mint a fresh pin after the
  file changed.
- Attached secrets redact: `foo-<secret>`, `backup_<secret>.txt`,
  two secrets with no separator, Telegram bot URLs. JSON header
  dumps, later cookie pairs, symbol passwords, Slack/Discord
  webhook URLs, nested-JSON generic secrets, and double-encoded
  blobs are covered. Comment-split, homoglyph, fullwidth, rot13,
  and reversed secrets redact when a specific provider kind
  trips. Pagination cursors (`page_token`) stay readable.
- Scan flags cloud metadata endpoints, per-URL plain HTTP, MCP
  shell launchers, invalid JSON (never pinned), broad
  permissions, and hidden-Unicode phrase evasions. Deep or
  symlinked directories are reported as skipped, not scanned.
- Loop fingerprints use canonical JSON; reformatting identical
  arguments no longer resets the runaway-loop count.
- `demo.sh` uses an isolated synthetic transcript instead of
  reading your real Claude Code transcripts.

### CI

- release.yml duplicate `env:` key fixed (it failed instantly
  on every push). Actions are SHA-pinned. CI downloads the
  pinned official Blood 0.0.25 archive per platform and
  verifies its SHA-256 instead of running an installer script.

## Unreleased — re-audit 1 of 5 (2026-12-28)

First of five full re-audit repetitions ordered after v0.2.0.
Critical/high first; every finding reproduced before fixing.
Full report: `REAUDIT-1.md` (local audit record).

### Security fixes

- Generic secrets in JSON-quoted form (`{"api_key": "..."}`) are
  redacted; JSON-escaped quotes no longer break the matcher.
- Space/tab-split, URL-percent-encoded, and HTML-entity-encoded
  provider keys are redacted. Distinctive prefixes match
  case-insensitively, a placeholder word appended to a real key
  no longer exempts it, and one extra character no longer
  cancels exact-length key redaction.
- Authorization Basic/Token/ApiKey, Cookie/Set-Cookie session
  values, XML-tagged secrets, PGP private-key blocks, age secret
  keys, and Slack app tokens are covered. Private-key matching
  is bounded: prose mentioning the header stays readable and
  repeated headers are no longer quadratic.
- Shell indirection is judged: `F=.env; cat $F`, `${x:-.env}`,
  brace expansion, credential-matching globs, flag-attached
  references (`grep -f.env`), and more wrappers (`timeout`,
  `bat`, `busybox`, `doas`, ...). Environment and secret-store
  dumps (`env`, `printenv`, `/proc/*/environ`, Vault/AWS/gcloud/
  kubectl secret reads) ask first. More destructive commands ask
  (`shred`, `dd of=`, docker volume delete, kubectl delete,
  terraform destroy, ...).
- More credential stores classify as deny: service-account
  keys, terraform state/vars, vault token, wallet files, shell
  history, `/etc/shadow`, XDG docker/gcloud/solana config, and
  backup spellings (`cert.pem.bak`).
- Grep/WebFetch/unknown tool responses are redacted
  shape-preservingly instead of failing open (image payloads
  excluded).
- `init`/`setup` refuse unreadable (invalid-UTF8) settings
  instead of overwriting them without backup; a failed backup
  aborts the write; settings/config/backup files are written
  owner-only (0600, or stricter existing mode); a symlinked
  parent directory is refused; a spoofed `PWD` no longer
  redirects project init.
- `init --command` uses a whitelist charset: tab and other
  shell-significant bytes reject, so an installed command is
  always recognizable by doctor/remove.
- Duplicate JSON keys are refused at any nesting depth in
  settings and OpenCode config. The JSON parser is strict:
  invalid escapes and numbers reject, surrogate pairs decode,
  control characters round-trip instead of becoming spaces.
- Doctor reports unreadable settings, hooks under a matcher or
  type that never runs, and a missing PostToolUse binary.
- Setup base URLs: cloud-metadata spellings (case, trailing
  dot, IPv4-mapped/expanded IPv6, non-canonical numeric IPv4)
  reject, ports must be 1-65535, and plain http is accepted
  only for localhost.
- CI/release workflows: least-privilege permissions (build
  jobs read-only, publish alone writes), checkout credentials
  not persisted, release builds check out the tag being
  released and assert tag == package version, tag passed via
  environment instead of shell interpolation, release runs
  serialized per tag.

### Docs

- README, site, and llms.txt platform claims updated to the
  four CI-built v0.2.0 binaries; install instructions verify
  the single downloaded file against SHA256SUMS; the
  allow_paths answer now states user-level only.

## v0.2.0 — 2026-12-28

Platform expansion plus the three adversarial audit rounds
below, which were unreleased until now.

### Platforms, with verification level per artifact

- **Linux x86_64**: built, format confirmed, version and hook
  fixture round-trip run natively; full test suite and Claude
  Code harness on this platform. Generic CPU floor
  (`BLOOD_CPU=generic`), no AVX2 requirement.
- **Linux arm64** (new): cross-compiled from Linux x86_64 and
  executed under QEMU, then verified natively: the CI
  `ubuntu-24.04-arm` job builds, tests, and smoke-runs it
  green (2026-12-28).
- **macOS arm64** (new): built by CI on `macos-15` (the local
  build host has no Apple SDK); test, check, lint, build, and
  hook smoke green there (2026-12-28). The release binary is
  the CI-built artifact.
- **Windows x86_64**: joined after its first green CI run on
  2026-12-28 (`windows-2025`); the release binary is that CI
  artifact. Blood calls the target experimental upstream.
  (An earlier draft of this section said no Windows binary;
  that was stale within the same day.)
- CI matrix added (`.github/workflows/ci.yml`): ubuntu-24.04,
  ubuntu-24.04-arm, macos-15, windows-2025; Blood 0.0.25 from
  the official installer, test/check/lint/build plus a hook
  redaction smoke per platform.

### Portability fixes

- Home resolution falls back to `%USERPROFILE%`, then
  `%HOMEDRIVE%%HOMEPATH%`, when `HOME` is absent (Windows).
- Windows credential paths classify like POSIX ones:
  `C:\Users\u\.ssh\id_rsa`, `~\.aws\credentials`, and
  `..\.env` deny; `.env.example` still allows.
- Hook recognition accepts `bloodwall.exe`, backslash paths,
  and quoted paths with spaces; foreign commands containing
  the text are still not counted or removed.
- `init` finds a local `bloodwall.exe`; `doctor` treats a
  `.exe` file as executable (Windows has no exec bit) and
  understands backslash and quoted hook paths.

## Audit round 3 (2026-12-28, shipped in v0.2.0)

Final round of the three-round adversarial series; residuals
from rounds 1–2 closed, then concurrency, fuzzing, and docs.
Full report: `AUDIT-ROUND3.md`.

### Security fixes

- Line-split secrets are redacted: a key broken across a
  newline (literal, CRLF, JSON-escaped, or literal `\n` text)
  is joined inside the token before scanning. Wrapped prose
  keeps its line breaks.
- Base64/hex-encoded secrets are redacted whole when the
  decoded text is mostly printable and itself contains a
  recognizable secret. Checksums and lockfile integrity hashes
  decode to binary and stay untouched.
- One invalid-UTF-8 byte in tool output no longer fails the
  whole hook payload open: payloads are converted lossily
  (invalid bytes become spaces) with a 16 MiB stdin cap.
- Symlink targets are resolved for Read/Edit/Write and shell
  reader commands, so `notes.md -> .env` is denied like the
  direct read. `*.env` file names are credential paths.
- Parallel `init`/`setup`/`scan` are serialized with an
  advisory state lock; concurrent init no longer duplicates
  hook entries.

### Performance

- Corpus-v1 re-run unchanged: PostToolUse 256 KiB p50
  12.81 ms / p95 16.68 ms (v0.1.0: 57.74 / 105.19), recall
  and precision unchanged. 1 MiB probes: about 58 ms median
  word-shaped output, about 39 ms dense base64; no 1 MiB
  target is claimed.

### Docs

- README, site, and BENCHMARK updated with the audit-build
  numbers; v0.1.0 figures kept as the release record.
  `.gitignore` now covers local report/PR working files.

## Audit round 2 (2026-12-28)

Second adversarial round; findings reproduced first, then fixed
with regression tests. Full report: `AUDIT-ROUND2.md`.

### Security fixes

- `setup` validates its inputs: `--base-url` must be http(s)
  with a host, no embedded credentials, no whitespace or shell
  characters, never a cloud metadata endpoint; the printed
  export line is single-quoted. `--env-var` and `--model` are
  charset-validated.
- Strict flag parsing on init/setup/doctor/report: unknown
  flags, positional arguments, duplicate value flags, and
  missing values are usage errors (exit 2) before any side
  effect.
- Settings with duplicate top-level or hooks keys are refused
  by init/remove and reported by doctor, instead of being read
  differently from how Claude Code reads them.
- A corrupt or wrong-schema `pins.json` no longer resets
  silently: scan refuses (exit 2) without overwriting, and
  `--accept-pins` is the explicit recovery that moves the
  corrupt file aside.
- Zero-width-split secrets and instructions are normalized
  before redaction and scanning, including the JSON-escaped
  form. Innocent zero-width text is left byte-identical.
- Hook command recognition is strict, so foreign entries that
  merely contain the text "bloodwall" are neither counted by
  doctor nor deleted by `init --remove`. A no-op remove exits
  1 with no side effects, and symlinked settings/config files
  are refused instead of replaced.

### Robustness fixes

- `report` arithmetic saturates instead of crashing on absurd
  token or price values; negative, float, and exponent token
  values are rejected and counted broken. Fields are read from
  the message/usage objects only, and broken or future
  timestamps no longer enter the window.
- Price rows need a model and a valid `effective_from`;
  negative/float amounts and duplicate model+date rows are
  rejected with warnings in both human and JSON output.
- Doctor checks config schema, per-line event JSON, pin
  schema, and that the hook binary is a regular executable
  file, not a directory or a non-executable path.
- Scan never descends symlinked directories, dedupes repeated
  files by inode and symlink content, and reads binary files
  lossily so an embedded secret is a finding, not an error.
- BOM-prefixed hook payloads are accepted. Event and session
  logs rotate (5 MiB / 1 MiB, one generation kept).

## Audit round 1 (2026-12-28)

Adversarial self-audit of v0.1.0; every item below was reproduced
against the release binary first, then fixed with a regression
test. Full report: `AUDIT-ROUND1.md` in the repository root
(local audit record).

### Security fixes

- Hook payload fields are now read from the top level of the JSON
  object only, last duplicate wins. A nested object inside
  `tool_input` could previously shadow the real `command` or
  `tool_response` and hide it from policy/redaction.
- Secrets split by JSON escaping (`\u0061` inside a key) are
  decoded before scanning, so they no longer reach the model
  intact.
- Project `.bloodwall.toml` can only tighten policy. It can no
  longer relax credential denial via `allow_paths` or raise
  loop/budget limits, so a cloned repo cannot ship a config that
  un-denies `.env` reads.
- Shell guard sees through wrappers and nesting: `bash -c`,
  `env FOO=1`, `sudo -u root`, `xargs`, `--file=.env`, `dd if=`,
  `curl -F file=@.env`, glob spelling (bracket expressions), and case variants (`.ENV`) are judged like the plain
  read. Inline interpreter code naming a credential path asks.
- Destructive variants ask: `git clean -f`, force refspec
  (`git push origin +main`), `chmod -R 0777`, lowercase SQL
  `drop table`, `find -delete/-exec`, `sh <(curl ...)`.
- `.envrc`, `.git-credentials`, `*.p12`/`*.pfx` are denied;
  public keys (`id_*.pub`) are no longer false-denied.
- Event details and decision reasons are redacted before they
  are stored or shown, so a secret riding in a command fragment
  is not persisted.

### Performance

- PostToolUse at 256 KiB: p50 about 16 ms on corpus-v1, down
  from about 58–73 ms in v0.1.0 (p95 still noisy on a shared
  VM; the 50 ms p95 target is not claimed as met). The response
  is scanned once instead of twice, matchers dispatch on the
  first byte, and PreToolUse skips path normalization for tokens
  that cannot be credential paths.

### Docs

- Site canonical/OG/sitemap/llms URLs now point at
  `https://yanstd.dev/bloodwall/`, where the site actually
  lives.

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
