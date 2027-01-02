# Changelog

## Unreleased

- Audit-priority tier (200 tests, verify corpus 76 -> 108
  cases): NotebookEdit `notebook_path` credential ask;
  relative `BLOODWALL_HOME` rejected (planted repo config
  cannot weaken policy); indirect-script guard (writing or
  running a local script that references a credential path
  asks, split-concatenated paths caught, julia/Rscript/tsx/
  swift/osascript/pwsh/nu inline code and awk `getline`
  judged, ordinary scripts and env lookups pass);
  recursive-sweep asks (`grep -r .`, `rg --hidden .`,
  `tar -cf out.tar .`, `zip -r .`, `cp -r .`, `git add -A`,
  `git commit -am`; scoped subtrees pass); many-secret
  redaction quadratic fixed (1 MiB env dump ~1.8 s ->
  ~0.17 s p50 on the audit VM, BENCHMARK.md addendum with
  realistic-text latency); docs numbers separated
  (v0.3.5 binary 190/54 vs main 200/108) with a CI grep gate.
  PR #48 review fixes: python3 -I script detection, grep/rg
  option operands, zip -rq / cp -a clusters, every cp/rsync
  source, .env.sample.local not a template, process.env /
  import.meta.env lookups pass, nested bash -c script
  inspection, cd-relative script resolution, symlinked
  script judged by target, apply_patch move destination,
  .tsx scripts, scoped git add -A passes, JWT segment cache
  isolation.
  Unreleased, not in the v0.3.5 binary.

- Secret-printing command guard (198 tests, verify corpus
  64 -> 76 cases): commands whose whole job is printing
  credential material ask first, because output lands in
  the transcript verbatim and later redaction cannot
  un-send it: `terraform/tofu output -json|-raw`, `show`
  (plain `output` masks sensitive values and passes),
  `gh auth token`/`--show-token`, `docker inspect`,
  `docker compose config`, `kubectl config view --raw`,
  `aws configure get`/`get-session-token`/
  `get-login-password`, `gcloud auth print-*-token`,
  `az account get-access-token`, `vault read`, `bw get`,
  `sops -d`, `systemctl cat`, `git config --list`.
  Ordinary neighbours pass (`docker ps`, `kubectl get
  pods`, `terraform plan`, `git config user.name`).
  Unreleased, not in the v0.3.5 binary.

- Stale-edit Bash guard + CI toolchain grounding (192 tests,
  verify corpus 58 -> 64 cases): a line-addressed in-place
  edit asks first (`sed -i`/`-i.bak`/`--in-place` with a
  numeric or `$` address such as `'5d'`, `'3,7d'`,
  `'10s/old/new/'`, and `perl -i` whose code compares `$.`
  against a numeric literal), because remembered line
  numbers edit the wrong line silently when the file changed
  since the read; content-addressed edits pass
  (`sed -i 's/old/new/'`, `sed -i '/old/d'`, regex address
  with a relative end), as does any `sed` without `-i`.
  Self-truncation denies: the same file as input and as a
  truncating `>` output in one command or pipeline
  (`cat f > f`, `sort f > f`, `> f < f`, `cat f | sort > f`)
  is emptied before it is read, so the reason names the
  temp-file-plus-`mv` fix; `>>` append, different files, and
  text arguments (`echo f > f`) pass. `explain` carries both
  kinds (`stale-line-edit`, `self-truncation`) with safer
  alternatives. `scan --ci` also compares workflow Blood
  version references (`BLOOD_VERSION`, release-download URL,
  `blood toolchain install`, `blood-<version>-` asset names;
  comments ignored) against the sibling `package.blood`
  toolchain pin when one is present and reports a heuristic
  medium `ci-blood-toolchain-mismatch` per distinct wrong
  version; matching references and a missing pin stay
  silent. Not covered: `awk -i inplace`, `ed`/`ex`, editor
  `-c`, interpreter code opening files itself, `sed -f`
  script files, group/subshell redirects (`{ cat f; } > f`),
  and symlink/hardlink or absolute-vs-relative same-file
  identity. Unreleased, not in the v0.3.5 binary.
- Toolchain: Blood 0.0.28 -> 0.0.30 in CI, release, and
  harness workflows, with the four official v0.0.30 archive
  SHA-256 checksums pinned; the Linux x86_64 archive was
  downloaded and checksum-verified locally. Breaking changes
  in 0.0.29 (@sealed/impl visibility, per-package store
  scoping) and 0.0.30 (lent-local rebinding/view-escape
  rejection, pkg/grammar limits, Clang 18+ floor on
  non-Windows AArch64) needed no source change: gate on
  0.0.30 is 190/190 tests, check ok, lint 0. README
  translations aligned to v0.3.5 / 190 tests / verify 54.
- Toolchain/lock-move gate: `blood update` and
  `blood rewrite --apply/--allow-dirty` ask first (preview
  passes); MCP launch-surface audit in instruction scan:
  mutable @latest/:latest tags, Docker without digest,
  filesystem-root/home server arguments, and piles of
  secret-looking env vars. Verify corpus 54 -> 58 cases.
  `git worktree remove` now asks even without --force:
  ignored files inside vanish silently otherwise.
  Unreleased, not in the v0.3.5 binary.

## v0.3.5 — 2027-01-01

Guard release: everything built on main since v0.3.4 ships
in the binary — outbound and session guards, Blood manifest
and skill-bundle audits, false-green/CI scans, persistence
and install guards. Tests grew 162 to 190, verify corpus
54 cases, Blood 0.0.28.

- New-dependency install guard + PR42 minor fixes (190
  tests, verify corpus 54 cases): installing a registry or
  URL/git package an agent named (npm/pnpm/yarn/bun/npx,
  pip/uv/poetry/pdm/pipx, cargo, go, gem, composer) asks
  first, as does editing dependency declarations in a
  manifest, because hallucinated package names are
  registered by attackers (slopsquatting; USENIX Security
  2025 measured 19.7% of recommended packages nonexistent).
  Frozen/lockfile installs, local paths, and packages
  already present in a local lockfile pass without asking;
  bloodwall has no network, so it never claims a package
  exists or is safe. `[guard] install = "off"` (user config
  only) disables the ask. Explicit `git add`/`commit` of a
  credential file is denied. PR42 minors: unreadable skill
  bundle files/directories are findings, git config reads
  no longer ask/deny as writes, Edit persistence judges
  only `new_string`, explicit `--as-consumer` sources that
  cannot be read error instead of silently scanning zero,
  false-green sibling-package lookup stops at the scan
  root, and skill-bundle discovery falls back per explicit
  path.

- Skill-bundle pin, persistence-write guard, and Blood
  as-consumer audit (190 tests, verify corpus 48 cases):
  `scan --skills [PATH...]` heuristically audits whole skill
  bundles (SKILL.md plus every script, `node_modules` read,
  symlinks judged by resolved target, capability summary)
  and hash-pins each bundle as one unit (`skill:<path>` in
  pins.json); a changed bundle is a high `pin-changed`
  finding until `--accept-pins`, and a first-seen bundle
  with high findings is never pinned. The hook asks before
  running a Bash script from a bundle that is unpinned,
  changed since its pin, or carrying high audit findings.
  Persistence writes (agent memory/instructions/settings,
  shell rc files, git config/hooks) ask first in the hook;
  writing hook-install, non-official base-URL, or
  sandbox/approval-off content into them is denied, as is
  any persistence write while the lethal trifecta is armed
  (`git config core.hooksPath` and credential-helper/alias
  writes deny too). `scan --as-consumer [PATH...]`
  heuristically compares `pub fn` needs against manifest
  caps per cap (needs exceeding caps, broad needs, unused
  caps) and names the `allow_ffi`/`allow_callbacks` edge;
  no pins, no state. All three are labelled heuristic,
  execute nothing, and exit 1 on medium-or-higher findings
  or when nothing was scanned. This repo scans clean under
  `--as-consumer`, `--false-green`, and `--ci`. Regression:
  `tests/test_guard_tier1.sh` sections I-L and two new
  Claude Code harness scenarios (persistence ask,
  unpinned-skill ask; 7/7 local).

- Static audit scans + doctor/explain/completions hardening
  (190 tests, verify corpus 48 cases): `scan --false-green
  [PATH...]` heuristically audits test weakening (test files
  without tests/assertions, skip/xfail/todo, `exit(0)` in
  tests, unclaimed `.blood` test batches outside `src/` unless
  a sibling `package.blood` claims them, tautological or
  swallowed assertions); `scan --ci [PATH...]` heuristically
  lints GitHub Actions workflows (`pull_request_target`/
  `workflow_run` checking out PR code, event title/body/
  head_ref interpolated into `run:`, `permissions: write-all`,
  actions pinned to tags/branches instead of full SHAs,
  `secrets: inherit`, stale Blood cache paths
  `~/.cache/blood/pkgs` and `v1/ws`, toolchain cache/download
  without pin/checksum). Both are labelled heuristic, support
  `--json`, write no pins/state, and exit 1 on medium-or-higher
  findings or when nothing was scanned; this repo scans clean
  under both. Instruction-file integrity is integrated into
  the normal `scan` (AGENTS/CLAUDE/GEMINI/cursor rules/agent
  settings, also default candidates): hidden bidi/tag/
  zero-width unicode, sandbox/approval disabling,
  `disableAllHooks`, base-URL redirection, dangerous hook
  commands, unpinned MCP fetch. `doctor` validates the
  UserPromptSubmit hook binary like Pre/PostToolUse, flags
  unknown config keys/sections, reads project
  `.bloodwall.toml` (tighten-only; ignored keys named,
  weakening values there are ignored, not problems), and
  reports dedup-store status (mode, blocks, bytes, hash
  verification, corrupt/stray entries). `explain` discloses
  that stateful guards (loop/budget/trifecta/snapshot) and
  config are not evaluated, warns on unknown tools, and gives
  safer alternatives for unparseable/budget/trifecta kinds;
  `verify` adds apply_patch/WebFetch/NotebookEdit/unparseable
  cases (48 total with the persistence cases above). Completions for bash/zsh/fish/powershell
  cover the same flags (zsh/fish/powershell gained
  explain/verify parity).

- PR41 CodeRabbit hardening: manifest audit is token-aware and
  root-scoped (string contents and Dep/Grant caps never declare
  or grant root authority; `allow_ffi: false` grants nothing),
  Git dependency pins are judged per dependency (branch,
  unpinned, non-SHA rev, and `file://` named per dep; one pinned
  dep masks no sibling), MCP split-payload descriptions are
  JSON-decoded by a string tokenizer (escaped keys/values and
  mid-word splits join; a `description` inside another string is
  not a key), the false-green sibling-package exemption walks
  ancestor subpackages but the root package no longer exempts
  its own `fixtures/`, and doctor/state report duplicate config
  keys, broad home-directory `allow_paths`, `v`-prefixed
  toolchain pins, unverified/unreadable dedup blocks, and stray
  or unreadable snapshot entries. `scan --caps-json` deps now
  carry `source_kind` and structured `git` pin fields; root
  `ffi.allow_ffi` is the root's own allowance only.

- Tier1 wiring + guard valves + Blood caps statement:
  the Claude Code matcher now covers
  `Write|Edit|NotebookEdit` (secret-embed writes actually
  reach the hook; a pre-Tier1 matcher is a doctor problem),
  `matcher_covers` requires them, doctor checks the
  UserPromptSubmit hook (count, no matcher, options), and
  the Claude harness settings use the new matcher.
  `explain`/`verify` reach hook parity: `blood pkg add`
  asks (also via sudo/env/tab/`bash -c`, judged on the
  shell tokenizer), Write/Edit to `.env` asks, Grep/Glob
  credential paths deny (Grep's content pattern is not a
  path), prompt secrets deny; verify corpus is 33 cases.
  Grep/Glob credential-path denial is in the engine, and
  the OpenCode adapter honours `fail_closed` (config in
  either file, engine exit/error blocks before and
  withholds after instead of failing open). New
  `[guard] trifecta|outbound|snapshot|prompt = "on"|"off"`
  valves: only the user's config can turn a guard off, a
  project config can only turn it back on;
  `injection_mode = "off"` also disarms the trifecta deny,
  and `looks_private` no longer arms on bare secret/api_key/
  token words in search patterns or source paths.
  PostToolUse trifecta marking is single-pass off the
  `plan_post` plan and config loads once per hook call.
  `scan --cap-diff` handles multi-line caps lists and
  strips comments. Snapshots prune with
  `state.retention_days` (MANIFEST mtime, symlink-safe)
  and doctor reports snapshot count/bytes.
  `scan --caps-json [PATH...]` prints a heuristic
  effective-authority statement per `package.blood`
  (declared caps or omitted = all locally/none fetched,
  test_caps, Dep caps/source, Grant via chains,
  allow_ffi/allow_callbacks, toolchain, package.lock
  presence/ref) and exits 1 when caps are omitted, broad,
  or FFI is allowed, for CI gating. Regression:
  `tests/test_guard_tier1.sh` plus guard2/policy/install/
  explain unit tests and the OpenCode adapter test.

- Seven guard deepenings: `scan --cap-diff OLD NEW` reports
  capabilities added between two Blood manifests (exit 1 when
  any added, broad Net/Process/Db/FFI/TLS/Crypto named);
  `blood pkg add` / `blood toolchain install` asks before
  downloading unreviewed Git code; `doctor` compares the
  `package.blood` toolchain pin with `BLOOD_VERSION`/PATH
  presence (binary not executed: no Process capability);
  MCP split-payload scan joins tool descriptions and flags
  instruction phrases split across them; lethal-trifecta
  tracking denies outbound calls after a session both read
  private data and received injection-flagged content;
  destructive asks first save a bounded worktree snapshot
  under `~/.bloodwall/snapshots/` (depth 2, <=200 files,
  <=8 MiB, credential names skipped, not a git stash);
  UserPromptSubmit hook (installed by `init`) blocks prompts
  containing a literal secret, kinds only, value unrecorded.

- Blood ecosystem audit in `scan`: `package.blood` /
  `workspace.blood` / `.blood` sources are checked for missing
  caps (omitted caps allow all host access locally), broad
  Net/Process/Db caps and root Grants, unpinned/branch-pinned
  Git deps and `file://` deps (Blood has no central registry),
  `allow_ffi`/`allow_callbacks`, unaudited crypto/TLS deps,
  early MCP-suite deps, unpinned toolchain, and
  `std.Unsafe`/FFI in sources. Directory scans now read
  `.blood` files; no-PATH scan also checks `package.blood`
  and `workspace.blood`. Heuristic text audit with comments
  stripped, not a compiler; clean manifests are hash-pinned
  like other scanned files.

- Outbound secret guard + loop-cycle detection + `explain` /
  `verify` commands. PreToolUse now denies writing a literal
  secret into a file (Write/Edit/NotebookEdit/apply_patch;
  credential-file writes such as `.env` still only ask) and
  sending one through a network command (curl/wget/ssh/rsync
  and similar, or any URL-bearing command); a secret in
  WebFetch/MCP arguments asks. Env-var references and
  placeholders pass. Reasons name kinds only, never values.
  Loop guard also stops A-B-A-B oscillation at the same
  threshold as identical calls; a changed result resets it.
  `bloodwall explain [--json] [--tool NAME] [--input TEXT]
  [--] COMMAND...` prints decision/kind/reason/safer
  alternative (exit 1 on ask/deny, nothing executes).
  `bloodwall verify [--json]` runs a built-in guard
  corpus through the same decisions. COMPARISON.md adds a
  dated, source-linked comparison against
  destructive_command_guard, Guardrails AI, caveman, and
  headroom, including where each is stronger.

- Toolchain: Blood 0.0.26 -> 0.0.28 in CI, release, and
  harness workflows (four-platform archive SHA-256 values
  from the official v0.0.28 release notes; the Linux x86_64
  archive was downloaded and checksum-verified locally).
  Blood 0.0.27's explicit tls/crypto capabilities and
  stricter ownership/manifest checks and 0.0.28's
  OpenSSL-backend removal do not touch bloodwall: no
  tls/crypto/http/mcp package, no root Grant entries, caps
  stay Stdio/Env/Fs/Clock. Gate on 0.0.28: 162/162 tests,
  check ok, lint 0 findings, generic build ok.

- Codex harness now runtime-proves `apply_patch` and MCP, not
  just Bash (`adapters/codex/harness.mjs`, verified 2026-12-30
  against codex-cli 0.164.0-alpha.9 + bloodwall 0.3.4, local
  mock Responses provider, no account/key): baseline capture
  records the genuine Bash / `apply_patch` / `mcp__demo__leak`
  payloads while the secret leaks and `.env` is deleted;
  protected, the cat and the `.env` patch are denied, an
  ordinary patch lands, and Bash + MCP output reach the model
  only redacted. The mock model gets a catalog cloned from
  `codex debug models` (an unknown slug is never offered
  `apply_patch`; MCP tools are un-deferred) plus a generated
  stdio MCP server. Still unit-only: a secret inside an
  `apply_patch` PostToolUse string and MCP shapes other than
  the captured `{ content: [...blocks] }` object — see
  `adapters/codex/README.md`.
- Consented real-session collection kit
  (`benchmark/consented_collection_kit.py`, guide
  `benchmark/COLLECTION_KIT.md`): the guided front door for the
  real-session Q3 cost-delta and injection FP measurements,
  which stay unmeasured (null, not 0) on the maintainer
  machine — re-audited 2026-12-30 across Claude Code, Codex,
  and OpenCode stores (env overrides honoured, OpenCode
  storage records and `opencode.db` checked, other local agent
  directories placeholder/empty, mock transcripts excluded):
  still 0 eligible sessions, 0 tool outputs. The kit is
  inventory-only without `--i-consent` (no transcript content
  read), replays all three formats locally with consent,
  refuses `--assume-clean` without consent, fails closed on a
  privacy self-check (home/cwd/transcript-dir/username and
  path/email shapes) before writing, suppresses per-session
  distributions below 5 sessions, and writes aggregates only
  outside the repo by default.
  `benchmark/real_session_replay.py` and
  `benchmark/injection_real_session_fp.py` now parse Codex
  rollouts and OpenCode storage/SQLite sessions as well as
  Claude Code transcripts, honour `$CLAUDE_CONFIG_DIR` /
  `$CODEX_HOME` / `$XDG_DATA_HOME`, and refuse mock/harness
  transcript directories inside the repo. Fixture tests:
  `benchmark/test_consented_collection_kit.py` (9 tests,
  synthetic transcripts in a temp dir, stub hook).
- Dedup evaluation on a larger, realistic corpus
  (`benchmark/dedup_corpus.py`, 17 scenarios through the real
  hook binary; model-visible bytes, not tokens; raw output in
  `benchmark/results-dedup.json`, table and reasoning in
  `BENCHMARK.md`). Reruns whose large paragraphs stay
  byte-identical save 65–76% (build log x6 73.3%, pytest x6
  67.2%, crash stack x5 65.7%, 8 KiB read x5 76.2%); one mixed
  40-call session saved 45,860/161,371 bytes (28.4%, 16
  references) against a 100,920-byte store (2.20 store bytes
  per byte saved). Near-repeats save exactly 0 while still
  storing every variant: `go test -v` duration jitter x6
  (0/42,258, 41,328 B stored), per-line-timestamped app log
  x6 (0/58,254, 58,254 B stored), one changed line in an
  8 KiB output x5, and 20 unique 5 KiB reads (0 saved,
  103,240 B stored); a ~900 B paragraph repeated x10 also
  saves 0 under the 1024-byte threshold. Recall sensitivity
  (mixed session): recalling 25%/50%/100% of references nets
  +33,231/+20,602/−4,656 bytes, break-even recall rate 0.91
  (recall-call overhead excluded). Hook latency delta was
  within run-to-run noise (−0.05 to +1.46 ms median across
  shapes, sign flips between runs). **Decision: dedup stays
  default off** — the saving is concentrated in repeat-heavy
  work, the unpruned disk/retention cost is paid by everyone
  including zero-repeat sessions, and real-session
  exact-repeat share and model recall rate remain unmeasured;
  opt in (`hook.dedup_mode = "on"`) for stable build/test/read
  reruns. Revisit the default when real-session replay clears
  the bar stated in `BENCHMARK.md` and the store is bounded
  or near-repeats are handled. Corpus regression tests grew
  4 to 9 (`benchmark/test_dedup_corpus.py`); no behaviour
  change.

## v0.3.4 — 2026-12-29

Third agent and reversible dedup: a Codex adapter verified
against a real Codex runtime with a local mock provider,
opt-in reversible dedup of repeated large tool-output
blocks, real-session measurement tools (0 eligible sessions
on the maintainer machine, so those rates stay unmeasured,
not 0), installer staging fixes, and three rounds of
CodeRabbit hardening on shell stdin scope, scan pin
migration, and the adapters. Tests grew 135 to 162.

- Codex adapter (`adapters/codex/`): a thin command-hook
  adapter forwarding Codex `PreToolUse`/`PostToolUse` to
  the same `bloodwall hook` engine. Credential reads are
  denied before the tool runs; Codex has no
  `updatedToolOutput`, so redacted output reaches the model
  as a `decision: "block"` reason carrying exactly the
  redacted text, never the original. The ask tier blocks
  instead of prompting (no prompt decision in Codex hooks),
  which is stricter than Claude Code, never looser.
  Verified 2026-12-29 against codex-cli 0.164.0-alpha.9
  with a local mock Responses provider: `cat .env` denied,
  an echoed synthetic secret reached the mock only
  redacted, and the capture-only baseline leaked, proving
  the harness can see the difference. `apply_patch` and MCP
  paths are unit-proven against documented payload shapes,
  not yet runtime-proven; that limit is stated in the
  adapter README.

- Shell stdin scope fixes (CodeRabbit PR32): a sibling
  group's closing redirect no longer shadows the pipe
  producer feeding a read's group; an `exec` stdin binding
  survives intervening commands that do not replace stdin;
  a piped brace group or subshell inherits the producer
  stdin for a later `read` inside it; and pipeline
  assignment alternatives are judged separately instead of
  joined into one value (`cmd=echo` in the parent and
  `cmd='cat .env'` in a piped child now denies). Scan pin
  migration also keeps each alias pin's own `pinned_at`
  when upgrading it.

- Scan pin migration no longer approves anything silently
  (CodeRabbit PR31): a binary file pinned by an older version
  from its lossy text is a high `pin-changed` finding until
  `--accept-pins` approves upgrading it to an exact-byte pin
  (its exact bytes were never approved); a conflicting
  canonical/as-scanned alias pin blocks migration instead of
  being overwritten by it, so retargeting a pinned symlink
  still surfaces even when the new target was pinned directly;
  and a pre-canonical legacy pin is deleted only when its
  stored source is an absolute path that canonicalizes to the
  scanned file, never when a relative or foreign source might
  belong to a same-named file elsewhere.

- Reversible dedup of repeated large tool-output blocks
  (opt-in, `hook.dedup_mode = "on"` in your own
  `~/.bloodwall/config.toml`; default off, and a project
  `.bloodwall.toml` can neither enable nor disable it). After
  redaction, a blank-line-separated paragraph of at least
  1024 bytes passes in full the first time and its redacted
  text is stored owner-only under `~/.bloodwall/dedup/` by
  hash; a later identical block (same or later output) is
  replaced with a `[bloodwall dedup: repeated block <hash>
  ...]` reference, and the new `bloodwall recall <hash>
  [--json]` command prints the stored redacted original
  exactly. Only redacted text is stored, so recall cannot
  resurrect a secret; flagged injection-like output is never
  deduped; structural values, image/audio/video base64 data,
  and strings whose JSON escapes would unescape lossily are
  never rewritten; a same-hash different-text block is kept in
  full (the 128-bit FNV hash is not collision resistant, so
  replacement requires byte-identical verified content). If
  storing fails, the hook falls back to the non-dedup output
  rather than emitting an unrecallable reference. The store is
  not pruned by `state.retention_days`; delete
  `~/.bloodwall/dedup/` to clear it. Honest measurement
  (`benchmark/dedup_corpus.py`, synthetic, model-visible
  bytes not tokens): 8 KiB read x5 saved 76.2%, shared 2 KiB
  paragraph x4 saved 40.7%, within-output repeat saved 58.2%;
  unique large blocks, one-char-changed near-repeats, small
  repeats, and flagged blocks saved exactly 0 while unique
  blocks still cost store disk, and recalling every repeat
  nets a loss of the reference + note overhead (~378 bytes).
  No real-session savings percentage is claimed. Tests grew
  135 to 142.
- Injection real-session FP measurement tool
  (`benchmark/injection_real_session_fp.py`): replays recorded
  tool outputs from local Claude Code-format sessions through
  the hook in flag mode, aggregates only (no content, paths, or
  session ids; mock-harness transcripts refused/excluded;
  distributions suppressed below 5 sessions). Unlabelled
  sessions report a candidate flag rate with the FP rate null
  (a flagged output may be a real injection); flagged counts
  as FP only under `--assume-clean` owner attestation. On the
  maintainer machine: 0 eligible real sessions, so the
  real-session FP rate remains unmeasured, not 0
  (`real_session_fp` in `benchmark/results-injection.json`,
  preserved when the synthetic corpus regenerates; synthetic
  re-run on 0.3.3 unchanged except README paragraphs 0/36).
  Also: `wrap_value`/`collect_value` copy `Vec<u64>` spans with
  `v + 0`, which type-checks on both Blood 0.0.25 (`view u64`)
  and the pinned 0.0.26 (`u64`); regression assertions added to
  the existing wrap test (test count unchanged).
- `install.sh` now stages the downloaded binary inside the
  install directory and checks its version report there before
  the final rename, matching `install.ps1`: a wrong-version or
  broken download no longer replaces a working `bloodwall`
  before failing. Also refreshed the social preview for
  v0.3.3 (135 release tests, Claude Code + OpenCode).

## v0.3.3 — 2026-12-29

Eight optimizations in one pass: hook latency back down,
injection spotlight wrap, OpenCode adapter, report repricing
and per-session budget reporting, state retention pruning,
module split, lint at zero with a CI gate, and Blood 0.0.26.
Tests grew 117 to 135.

- Report USD budget eligibility is now per session, matching
  the hook: an old session with unpriced usage no longer labels
  a separate fully priced session "NOT enforced". Text and JSON
  (`budget_usd.sessions`/`sessions_enforced`/
  `sessions_not_enforced`, `enforcement_scope: "per-session"`)
  report the split, and the extra aggregation only runs when
  a USD cap is set. A malformed dotted key under a `[price]` or
  `[[price]]` header (e.g. `metadata.rate = 01`) again
  invalidates that price row instead of being silently kept.
- OpenCode adapter (`adapters/opencode/`): a thin plugin forwarding
  `tool.execute.before`/`after` to the same `bloodwall hook` engine,
  so credential-file reads are denied and secrets in tool output are
  redacted before the model reads them. Verified against OpenCode
  1.19.6 with a local mock provider; the ask tier blocks instead of
  prompting (no prompt channel in the before hook), and the adapter
  fails open like the Claude Code hooks. Not yet wired into CI.

- State retention pruning: guard events (`events.jsonl` and its
  rotated `.1`) and per-session loop logs older than
  `state.retention_days` are now pruned instead of accumulating
  forever. The default is 30 days -- events can embed redacted
  command fragments, so unbounded retention by default was the
  unsafe choice; `retention_days = 0` in your own
  `~/.bloodwall/config.toml` disables pruning explicitly, and
  values over 36500 clamp. A project `.bloodwall.toml` cannot
  move retention in either direction: it can neither weaken
  privacy by lengthening/disabling it nor wipe your guard
  history by shortening it. The hook prunes at most once a day
  (current session exempt), `init` prunes on install only
  (`--remove` never deletes state; JSON gains
  `retention_days`/`retention_pruned_events`/
  `retention_pruned_session_logs`), and `doctor` prunes before
  its checks and reports the counts -- its only mutation, so
  it is no longer strictly read-only. Pruning is race- and
  symlink-safe (state lock, per-file lock with identity
  re-verification, atomic replacement, no following planted
  links) and keeps anything it cannot date or safely replace:
  corrupt event lines, foreign files, symlinks, and all state
  when the config is unreadable. Config, pins, prices, and
  transcripts are never pruned; `report` guard-event history
  is bounded by retention.
- Report repricing per usage date: cost is now computed from
  dated usage buckets, each priced by the latest `prices.toml`
  row whose `effective_from` is on or before that usage date
  (in the report's day-boundary frame), instead of today's
  newest row applied to all history. Usage before the first
  row, future-dated usage, and usage without a timestamp are
  cost-unknown with the reason named, never priced at the
  newest row; the USD budget cap uses the same per-date
  pricing and stays unenforced when any session usage cannot
  be priced by date. JSON gains `price_rows` (every row
  applied, oldest first); `price_effective_from`/`price_source`
  remain, comma/pipe-joined when several rows applied.
- `prices.toml` now parses common TOML instead of only exact
  `[[price]]` blocks: `[price]` single table,
  `price = { ... }`, `price = [ { ... }, ... ]`, dotted and
  quoted keys, basic/literal/multiline strings with escapes,
  comments anywhere (including trailing), underscored and
  hex/octal/binary integers, unquoted TOML dates/datetimes for
  `effective_from`, CRLF and a leading BOM. Unknown top-level
  tables/keys warn once and are ignored without breaking later
  rows. Errors are honest: malformed syntax, duplicate
  keys/tables, conflicts, and wrong types (float/string
  amount, non-string model, negative or out-of-range amount)
  warn with a line number and the row is ignored, with parsing
  recovering at the next line; nothing is silently zeroed.
- Injection spotlight wrap (opt-in): `hook.injection_mode =
  "wrap"` spotlights flagged tool output between BEGIN/END
  UNTRUSTED TOOL OUTPUT markers, in addition to the warning
  and `quarantine` event (whose detail now names the mode:
  `wrap score N; wrapped K string value(s) ...`). The marker
  nonce is derived deterministically from the redacted content
  and verified absent from it, raw and JSON-decoded,
  case-insensitive, so the content cannot contain its own
  closing marker in plain or `\u`-escaped spelling; when no
  such boundary can be established the flagged output is
  withheld behind a same-shape placeholder. Every non-empty
  string value is wrapped with the `tool_response` JSON shape
  preserved; known structural values (`type: "text"`, common
  `mimeType`, image/audio base64 `data`) and object keys stay
  verbatim. `"flag"` remains the default and is unchanged,
  `"off"` still disables the check (doctor names it a
  weakening, unknown values are a doctor problem and keep the
  mode in force), and a project `.bloodwall.toml` can only
  tighten the mode (`off` -> `flag` -> `wrap`), never weaken
  it. Honest limits: wrapping only marks what the heuristic
  scorer caught; a missed injection passes unmarked. Measured
  with `benchmark/injection_corpus.py` (synthetic, seeded):
  24/24 positives flagged and wrapped, shape preserved, 0/24
  negatives flagged, 1/240 false positives in a synthetic
  clean session of prose/docs/code/logs (sender/data/send
  words co-occurring across paragraphs), 0/34 README
  paragraphs flagged; real-session FP rate unmeasured.
- Toolchain: Blood 0.0.25 -> 0.0.26 in CI, release, and
  harness workflows (pinned archives with official SHA-256
  from the v0.0.26 release notes). Audited the silent
  `{ CONST }` pattern change: no struct/variant shorthand
  pattern in `src/` binds a constant name, so no source
  change was needed.

## v0.3.2 — 2026-12-28

Injection flagging, completions and man page, report timezone
and USD budget cap, and a full external review hardening
pass. Audit report files were removed from the repository
root; their findings live in this changelog.

- Security-core review hardening: bounded shell variable
  expansion (no exponential stall), assignments resolved in
  execution order with `+=`, redaction no longer disabled by
  nested `type:image`, MCP object-form responses, or escaped
  structural keys; plain secrets no longer suppress variant
  (rot13/reversed/percent/split) detection; transformed
  redactions keep `updatedToolOutput` valid JSON; every Cookie
  pair redacted; encrypted PEM/PGP armor headers redacted;
  `allow_paths` matches at directory boundaries only; config
  comments no longer disable injection flagging or drop numeric
  caps, and an empty project config no longer resets user
  defaults; more credential paths (`.pgpass`, `.my.cnf`,
  `shadow-` backups, `.netrc~`, `*.keyring`, AWS CLI cache);
  generic-secret names widened (`database_url`, `signing_key`,
  `passphrase`, auth-token headers); injection phrases split by
  JSON-escaped newlines flag; `.environment` and
  `id_generator.py` are no longer denied.
- Installer/release hardening: strict `vX.Y.Z` version
  validation (argument and environment), https-only redirects,
  duplicate checksum entries refused, installed binary version
  verified; `install.ps1` architecture check, native exit-code
  checks, TLS 1.2; release publish asserts the exact asset set
  and attests `SHA256SUMS.txt` too; harness uses a free port
  with readiness checks.

- Review hardening: strict UTF-8 validation in hook payloads and
  lossy file reads (overlong/surrogate sequences no longer drop
  the whole payload), boundary-safe event truncation, top-level
  `mcpServers` extraction plus a whole-file pin beside per-server
  pins, unreadable `pins.json` treated as corrupt (scan exit 2,
  `--accept-pins` recovers), `init` adopts only the running
  binary (a foreign `./bloodwall` in the cwd is never adopted;
  `./bloodwall init` and PATH installs still work), relative
  ancestor-symlink checks, strict canonical JSON (bare tokens,
  unterminated strings, trailing commas are invalid), plain-http
  authority parsing (`localhost@evil`, `localhost.evil` are
  nonlocal), broader setup env-var denylist, Claude Code export
  line naming the chosen env var, `opencode.jsonc` refusal and
  `XDG_CONFIG_HOME` support, and `doctor` checks for
  `settings.local.json` `disableAllHooks`, hook
  `shell: "powershell"`, `injection_mode = "off"`, and bare
  `mcp__` matchers. Fish completions gain `report --tz`.

- `report --tz +H` and `report.tz_offset_hours` config move the
  report day boundary off UTC (whole hours, -12..+14), labeled
  in human and JSON output (`timezone`, `tz_offset_hours`).
  Default remains UTC. Project config cannot set it.
- `budget.session_cap_usd` caps a session in USD at rates from
  your own dated `prices.toml`, warning at
  `budget.warn_at_percent` and denying past the cap. If any
  model in the session lacks a usable price row the cap is
  not enforced, and `doctor`/`report` say so; no price is
  invented.

- `bloodwall completions <bash|zsh|fish|powershell>` prints a
  shell completion script for the full CLI surface, and a man
  page ships at `man/bloodwall.1`.

- Injection flagging (flag-only): PostToolUse scores tool output
  on weighted signals after redaction; score 5+ adds an
  untrusted-content warning and a `quarantine` event, content
  unchanged. `hook.injection_mode = "off"` disables it; project
  config cannot turn it off. Wrapping/quarantine of the content
  itself is not built yet.

## v0.3.1 — 2026-12-28

Small release, no behaviour change in the hook itself.
Everything here is about getting the binary onto a machine
safely and proving it stays honest.

- Verified install scripts: `install.sh` (Linux/macOS) and
  `install.ps1` (Windows) download the release binary,
  verify it against `SHA256SUMS.txt` (a mismatch installs
  nothing), and put it on `PATH` as `bloodwall`. Tested
  against the v0.3.0 release, including a tampered-asset
  rejection.
- Release provenance: each binary now carries a GitHub
  build-provenance attestation, checkable with
  `gh attestation verify --repo yanstd888/bloodwall`.
- Demo GIF in the README and on the site, rendered from
  the real `demo.sh` output.
- The Claude Code harness (real Claude Code 2.1.358, local
  mock server, five scenarios) now runs weekly in CI
  instead of only by hand; first dispatched run passed.
- `CONTRIBUTING.md`, issue and PR templates, and
  Dependabot for GitHub Actions.

## v0.3.0 — 2026-12-28

Five full re-audit repetitions after v0.2.0, critical/high
first, every finding reproduced before fixing, each
repetition merged only after the previous one was checked
and fixed (PRs #5, #6, #12, #13, #14). Tests grew 62 to 94.
This release ships that hardening; v0.2.0 binaries predate
all of it. Four platform binaries (Linux x86_64, Linux
arm64, macOS arm64, Windows x86_64), CI-built per platform,
generic CPU floor.

### Breaking

- A scan that scanned nothing now exits 1
  (`nothing_scanned`) instead of passing CI as clean.
- Setup requires an explicit `--target`; it no longer
  defaults silently and writes config.
- Doctor treats a hook command that cannot be found on
  `PATH`, a relative hook command, a neutered hook
  (matcher/`if`/async/sub-second timeout/non-executable
  binary), and `disableAllHooks` as problems, not healthy.
  A healthy verdict from v0.2.0 may not survive v0.3.0 —
  that is the point.

### Shell policy and credential guard

- Multiline commands are judged line by line: newline/CR
  are segment separators, so a benign first line cannot
  hide a destructive or credential-reading second line.
  Compound/subshell/keyword/function forms, unresolved
  program names (`eval`, variable, command substitution,
  ANSI-C, brace and glob programs), and attached
  interpreter inline code (`bash -c'…'`, `python3 -c'…'`,
  `node --eval=…`) resolve and judge. Heredoc bodies are
  code for interpreters, data for plain readers.
- Shell indirection is judged throughout: variable
  assignment and concatenation (`F=.env; cat $F`,
  `x=.e; y=nv; cat $x$y`), `${x:-.env}`, brace expansion,
  credential-matching globs, flag-attached references,
  wrappers (`bash -c`, `env`, `sudo`, `xargs`, `timeout`,
  `bat`, `busybox`, `doas`, ...), `dd if=`, upload forms
  (`curl -F file=@.env`), case variants (`.ENV`).
- Environment and secret-store dumps ask first (`env`,
  `printenv`, bare `export`, `compgen`, secret-bearing
  variable echoes, Vault/AWS/gcloud/kubectl secret reads);
  `/proc/*/environ` and shell history deny.
- More destructive forms ask: `xargs rm -rf`, `find
  -delete`, `git clean -fdx`, force refspecs including
  deletion (`:main`, `+main`), `chmod 0777`, lowercase and
  comment-split SQL, `shred`, `dd of=`, docker volume
  deletion (`--volumes=true` included), kubectl delete,
  terraform destroy and `apply -destroy`, broadcast kill,
  download-to-shell through `tee`/process substitution/
  `eval`.
- More credential stores deny: `.envrc`,
  `.git-credentials`, `*.p12`/`*.pfx`, service-account
  keys, terraform state/vars, vault tokens, keychain
  files, wallet files, `/etc/shadow`, XDG docker/gcloud/
  solana config, backup spellings (`cert.pem.bak`).
  Public keys (`id_*.pub`) are not false-denied. Symlink
  targets resolve for Read/Edit/Write and shell readers.
- Project `.bloodwall.toml` can only tighten policy; it
  cannot relax credential denial or raise loop/budget
  limits. Loop fingerprints use canonical argument JSON,
  so reformatting identical arguments no longer resets
  the count.

### Redaction

- Oversized payloads no longer fail open: stdin cap is
  64 MiB (scanned normally); anything larger is withheld
  behind a placeholder. Padding past the old 16 MiB cap
  used to cancel redaction entirely. One invalid-UTF-8
  byte no longer fails the whole payload open. Grep,
  WebFetch, and unknown tool shapes redact
  shape-preservingly (image payloads excluded).
- Evasion coverage: JSON-quoted and nested-JSON generic
  secrets, JSON-escaped quotes and whole-secret unicode
  escapes, space/tab/newline/comment/separator splits,
  zero-width (literal and escaped), homoglyph and
  fullwidth forms, percent- and entity-encoding,
  case-variant prefixes, placeholder-suffix and
  exact-tail-plus-one tricks, attached secrets
  (`foo-<secret>`, `backup_<secret>.txt`, Telegram bot
  URLs, two secrets with no separator), line-split and
  base64/hex/double-encoded blobs (decoded only when the
  result is mostly printable and itself trips the
  scanner, so checksums stay clean), rot13 and reversed
  forms including combined with a generic hit.
- More shapes: Authorization Basic/Token/ApiKey,
  Proxy-Authorization, Digest, Cookie/Set-Cookie later
  pairs and spacing forms, JSON header dumps, XML-tagged
  secrets, PGP blocks, age keys, Slack app tokens,
  Slack/Discord/Teams/Zapier/Make/IFTTT/Mattermost/
  webhook.site URLs, symbol passwords. Private-key
  matching is bounded and no longer quadratic on repeated
  headers. Pagination cursors (`page_token`) and
  documented placeholders stay readable on purpose.
- Event details and decision reasons are redacted before
  storage or display; hook stderr never carries a secret.

### Scan, pins, report

- Pin rug-pull bypasses closed: pins key both the
  canonical target and the as-scanned path, so retargeting
  a symlink or scanning under a different path spelling
  reports `pin-changed` instead of minting a fresh pin.
  `--accept-pins` never pins a high-severity file on first
  scan and is the explicit recovery for corrupt pins
  (moved aside, never silently reset).
- Scan flags cloud metadata endpoints, per-URL plain
  HTTP, MCP shell launchers, invalid JSON (never pinned),
  broad permissions, and hidden-Unicode phrase evasions;
  split secrets are found even beside a plain one;
  `.JSON` is recognized; deep/symlinked directories are
  reported skipped; long Unicode evidence lines no longer
  crash it.
- Report never silently drops non-UTF8 files: lossy read,
  valid lines counted, warnings in text and JSON.
  Garbage-suffixed JSON lines count broken, rotated
  `events.jsonl.1` is included, inode aliases count once,
  `.JSONL` is recognized. Dedupe is hash-based (100k
  messages: about 20 s before, 0.34 s after). Incomplete
  price rows report cost unknown instead of pricing at
  zero; arithmetic saturates instead of crashing.

### Install, setup, state

- `init` absolutizes the hook command and pins
  release-named binaries by absolute path; a relative
  `./bloodwall` adopted from the caller's directory is
  never installed. `--command` uses a whitelist charset.
- `init`/`setup` refuse unreadable settings, non-regular
  config targets (device, FIFO), symlinked files and
  ancestor directories; a failed backup aborts the write;
  backups cannot collide within one second; files are
  written owner-only; a spoofed `PWD` no longer redirects
  project init; no home directory means no writes instead
  of writing to the filesystem root. Duplicate JSON keys
  refuse at any depth; the JSON parser is strict.
- Setup validates base URLs (http(s) with host, no
  embedded credentials or shell characters, metadata
  endpoints refused in every spelling, plain http only
  for localhost), env-var and model charsets; provider
  collisions refuse instead of replacing an existing
  entry, user-added models survive updates, forced-schema
  dual-key configs refuse. Setup JSON is complete for
  every preset; `--json` errors are JSON; irrelevant and
  duplicate flags refuse; `--flag=value` and `--` work;
  per-command `--help` works; `init --remove` is
  idempotent. `fail_closed = true` actually blocks
  malformed payloads.
- State appends refuse planted symlinks/FIFOs; oversized
  event lines truncate instead of vanishing; event and
  session logs rotate; parallel init/setup/scan serialize
  on an advisory lock.

### CI, release, docs

- Actions SHA-pinned; CI downloads the pinned official
  Blood 0.0.25 archive per platform and verifies its
  SHA-256 instead of running an installer script.
  Release workflow: least-privilege permissions, builds
  the tag being released, asserts tag == package version
  and the built binary's own reported version == tag,
  tag passed via environment, runs serialized per tag.
  Version lives in two places bumped together
  (`package.blood`, `src/main.blood` `VERSION`).
- Benchmark method fixed (unique session per PreToolUse
  rep, stricter catch criterion, corpus hash, binary
  version recorded); corpus-v2 evasion set added (18/18,
  0 false positives). v0.3.0 run: corpus-v1 recall 35/35,
  0 false positives, PostToolUse 256 KiB p50 16.30 ms /
  p95 21.05 ms (one run, shared VM; BENCHMARK.md has the
  full table including the noisy PreToolUse tail).
- README, site, llms.txt, SECURITY.md refreshed to
  v0.3.0 claims; supported-versions table added; demo
  asserts all five steps.

### Still not built, stated plainly

- Injection quarantine is not built; scan flags
  injection-shaped text heuristically, tool output is
  not blocked.
- SUPERTOKEN `st-` keys have no dedicated pattern (shape
  unverified, none guessed); generic assignments are
  caught.
- Encoded detection is bounded; split-across-variables,
  encrypted, and image-hidden secrets pass.
  Download-then-execute across separate commands is not
  tracked.
- Budget cap counts measured tokens, not USD; report day
  boundary is UTC; cost-delta and task-success benchmarks
  are unmeasured; no savings claim is made.
- Session logs, pins, and backups accumulate; doctor
  shows counts, there is no pruning policy yet.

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
with regression tests.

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
test.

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
