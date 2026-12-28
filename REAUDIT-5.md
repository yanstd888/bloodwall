# Re-audit 5 of 5 — bloodwall (2026-12-28)

Fifth and final full re-audit repetition after v0.2.0,
critical/high first. Three lanes ran as a new attacker, a new
user following the README exactly, and a public-claims/release
reviewer. Every finding below was reproduced before fixing,
with synthetic fixtures only. Version stays 0.2.0 in
`package.blood`; main builds report `0.2.0+main`. `proto/`
untouched. Nothing here is in the downloadable v0.2.0
binaries; re-audits 1-5 are unreleased on main.

## Critical, fixed

- **RA5-A1** Newline was not a shell segment separator.
  `echo hi` followed by a destructive or environment-dump
  line on the next line was allowed, and a credential read
  on a later line dropped from deny to ask. Multiline is the
  normal shape of Claude Code Bash calls, so this was the
  largest bypass found in five repetitions. Newline and CR
  are separators now; comments, line continuation, heredoc
  bodies, herestrings, process substitution, and arithmetic
  are tokenized as shell actually parses them. Benign
  multiline commands and quoted mentions stay allowed.

## High, fixed

- **RA5-A2** Compound and keyword forms escaped judgement:
  subshells, brace groups, negation, `if/then`, and function
  definitions carrying destructive or credential-reading
  commands were allowed or only asked. Keywords are skipped
  and bodies judged; definitions are judged when defined.
- **RA5-A3** Program names were never resolved. `eval`,
  variable programs, command-substitution programs, ANSI-C
  quoted programs, brace-expansion programs, and glob
  programs all ran unjudged. Programs now resolve from
  assignments in the same command (including defaults and
  `$(echo …)` values); an unresolved program with
  destructive arguments asks; a glob program is judged as
  each dangerous program it could match. Benign resolved
  programs (`x=echo; $x hi`) stay allowed.
- **RA5-A4** Attached interpreter inline code escaped:
  `bash -c'…'` read credentials with no decision, and
  `python3 -c'…'`, `node --eval=…`, `ruby -e'…'`,
  `perl -E …` were unjudged. Attached and clustered forms
  are parsed and their contents judged for credential,
  environment, destructive, and download-execute behaviour.
  Benign inline code stays allowed; contents are judged,
  not blanket-asked.
- **RA5-B1** Following the README exactly left a new user
  unprotected while being told they were healthy: `init`
  from a release-named binary installed a bare `bloodwall
  hook` command that was not on `PATH`, and doctor reported
  healthy. Release-named binaries in the current directory
  are pinned by absolute path (strict name pattern; mimic
  names stay foreign), the highest version wins, and doctor
  treats an unfound `PATH` command as a problem.
- **RA5-B2** `setup --target claude-code --json` emitted
  truncated JSON and the manual preset ignored `--json`.
  Both emit complete valid JSON now.
- **RA5-C1** Version lived in three places and the release
  workflow only asserted `package.blood`, so bumping the
  package alone would ship a binary reporting `0.2.0+main`.
  The workflow asserts the built binary's own reported
  version equals the tag and fails with the two-place bump
  instruction (`package.blood` + `src/main.blood` VERSION).

## Medium, fixed

- **RA5-A5** Heredoc bodies were judged by accident of
  tokens: interpreter heredocs could slip, data heredocs
  mentioning a credential path were denied. Bodies are code
  for shells/interpreters, SQL for SQL clients, data for
  plain readers; substitutions inside unquoted bodies are
  still judged.
- **RA5-A6** Download-to-shell lost to a `tee` hop, spaced
  process substitution, and `eval $(curl …)`. Pipelines are
  tracked through `tee`/`cat`/base64, and executing a file
  downloaded earlier in the same command asks.
- **RA5-A7** `echo $DATABASE_URL`, `$GITHUB_PAT`, `$JWT`,
  indirect expansion, and alias assignments were allowed.
  Secret-bearing variable names ask; `$HOME`/`$PATH` and
  similar stay allowed.
- **RA5-A8** Destructive breadth: `--volumes=true`, refspec
  deletion (`git push origin :main`), `apply -destroy`,
  broadcast `kill -1`, and comment/newline-split SQL were
  allowed. All ask now; their benign neighbours stay
  allowed.
- **RA5-B3** Every `--json` error path now emits valid JSON
  with `ok:false`, command, error, and exit code.
- **RA5-B4** With `HOME` unset, init wrote to
  `/.claude/settings.json` and exited 0. No resolvable home
  (HOME, USERPROFILE, HOMEDRIVE+HOMEPATH) now fails clearly
  before writing; relative or root homes are refused; the
  hook still denies credential reads without a home.
- **RA5-B5** Corrupt state (state path is a file, config is
  a directory or dangling symlink) succeeded silently in
  init/scan/report. All fail before writing.
- **RA5-B6** No per-command help; `version extra` was
  misdiagnosed as unknown command. `scan --help`, `help
  scan`, `--help init` work; extra arguments are diagnosed
  specifically.
- **RA5-B7** `setup --preset X` without `--target` silently
  defaulted to OpenCode and wrote config. Target is
  required; nothing is written without it. Flags irrelevant
  to the chosen preset are refused.
- **RA5-B8** A scan that scanned nothing was
  indistinguishable from clean and passed CI. It exits 1
  with `nothing_scanned` in JSON. Deliberate breaking
  change: an empty scan is a misconfiguration, not a pass.
- **RA5-B9** `init --remove` was not idempotent; a broken
  `--command` exited 0; `--accept-pins` pinned a
  high-severity file on first scan. Remove is idempotent,
  command validation fails before writing, accept-pins only
  approves changed pins.
- **RA5-B10** `--flag=value` and `--` are supported
  consistently; duplicate flags (including mixed forms and
  aliases) are refused; `--days 0` is documented as all
  recorded time; usage errors no longer create state locks;
  doctor first-run output is three lines instead of eight.
- **RA5-C2** Public status lagged one repetition (README
  and llms.txt said re-audit 1-3). All surfaces say 1-5
  unreleased on main; latency figures are attributed to the
  unreleased re-audit 4 main build at every point of use;
  the README example shows the actual `generic-secret`
  kind and marker.
- **RA5-C3** Install instructions never put `bloodwall` on
  `PATH` and gave Linux-only checksum steps. Per-platform
  checksum and rename-before-init steps are documented in
  README, site, and llms.txt; build/benchmark commands
  carry `BLOOD_CPU=generic`; setup examples pass `--target`.
- **RA5-C4** Claims narrowed to behaviour: fail-open stated
  with its exceptions, prompt-injection-guard keyword
  removed (quarantine is not built), SUPERTOKEN `st-`
  described exactly, main-only behaviour marked unreleased
  per item, site FAQ structured data matches the visible
  FAQ, SECURITY.md states supported versions.
- **RA5-C5** `demo.sh` asserts steps 3-5 and explains how
  to get a binary instead of a bare 127. Benchmark scripts
  record binary version and source commit; the re-audit 4
  run's missing commit is stated as a provenance gap.

## Remaining-surface probes

Run against the integrated build before this report:
loop guard allows four identical calls and denies the
fifth; malformed payload under `fail_closed` exits 2 with
no output; scan pins a clean skill, then reports both
instruction-override and `pin-changed` after the file
changes; eight concurrent `init` runs all exit 0 and leave
exactly one PreToolUse and one PostToolUse entry. Redaction
encoding variants (base64, double base64, rot13, reversed,
zero-width, unicode escape, percent, HTML entity, comment/
space/newline split) and the over-64-MiB withhold were
probed on the pre-fix binary and held; policy changes do
not touch that path.

One false positive confirmed and carried as residual: a
generic assignment followed by prose (`API_KEY=<value>
done`) redacts the trailing word with the value. The README
example uses the colon form, which keeps the marker intact.

## Evidence

- `blood test` 94/94 (10 new re-audit 5 regression tests
  across policy, install, main, state), `blood check` ok,
  `blood lint` exit 0 with advice only, generic build ok,
  binary 1,131,560 bytes, version `0.2.0+main`.
- Lane probes: about 90 common agent commands stayed
  allowed; bypass variants asked or denied as tabled in
  the lane report. README humanizer-lint 89 PASS.
  `demo.sh` exit 0 with assertions; missing-binary mode
  exit 1 with instructions. JSON-LD and workflow YAML
  parse; FAQ structured data equals visible FAQ.
- Not re-run in this repetition: the Claude Code mock
  harness and the benchmark corpora. The last harness run
  was re-audit 4 (5/5) and the published benchmark numbers
  are the re-audit 4 run, attributed as such. Both must be
  re-run on the exact release binary before v0.3.0.

## Five repetitions, in one view

1. JSON-quoted generic secrets, shell indirection to
   credential files, environment dumps, settings overwrite
   on invalid UTF-8, release-workflow hardening; Grep and
   WebFetch stopped failing open.
2. Oversize padding cancelling redaction, attached and
   encoded secrets, pin path-spelling bypass, duplicate
   YAML key breaking releases, SHA-pinned CI toolchain.
3. Relative hook command executing whatever sat in the
   session directory, doctor false-healthy, `fail_closed`
   parsed and ignored, quadratic report, device/FIFO
   config replacement.
4. Pin symlink-retarget rug-pull, neutered-hook doctor
   blind spots, report silently dropping non-UTF8 files,
   benchmark method flattering itself, corpus-v2 added.
5. Multiline shell bypass, unresolved program names,
   attached interpreter code, new-user install that
   reported healthy while unprotected, version assertion.

Tests grew 37 (v0.1.0) to 94. Every repetition found at
least one high-severity hole in the neighbours of the
previous fixes, which is the honest argument for continuing
to audit after v0.3.0 rather than treating five as done.

## Residuals after repetition 5

- Injection quarantine is not built; the repo description
  still claims it and needs a maintainer edit.
- SUPERTOKEN `st-` shape unverified; no dedicated pattern
  is guessed. Generic assignments are caught.
- Encoded detection is bounded (one to two levels);
  split-across-variables, encrypted, and image-hidden
  secrets pass. Download-then-execute across separate
  commands is not tracked. Unknown heredoc programs are
  treated as data. Generic assignment redaction can swallow
  a trailing prose word.
- Session logs, pins, and backups accumulate; doctor shows
  counts, no pruning policy (std exposes no mtime).
- Budget cap counts tokens, not USD; report day is UTC.
- Cost-delta and task-success benchmarks unmeasured; demo
  video absent; scan heuristic recall unbenchmarked;
  harness not in CI.
- Release-named binary pattern refuses prerelease names by
  design; rename or use `--command`.

## What blocks v0.3.0

1. Merge this repetition; CI green on all four platforms.
2. Bump version in both places (`package.blood`,
   `src/main.blood` VERSION without `+main`); the release
   workflow now asserts the binary agrees.
3. Collapse the five Unreleased sections into one dated
   v0.3.0 section; refresh every v0.2.0 surface.
4. Re-run benchmark corpora and the Claude Code harness on
   the exact release binary; publish numbers with commit
   provenance.
5. Fix the repo description's injection-quarantine claim.
