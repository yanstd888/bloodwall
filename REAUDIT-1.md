# Re-audit 1 of 5 — bloodwall v0.2.0 (2026-12-28)

First of five full re-audit repetitions. Each repetition counts
only after everything found is checked and fixed, critical/high
first. Skills: `adversarial_cli_audit`, `codebase_audit_coverage`,
`cross_platform_release`. Target pinned: v0.2.0 tree, binary
719,872 bytes at start, 775,872 after fixes. Three parallel
read-only audit lanes (redact/policy, install/CI/docs, and a
hook/state lane that stopped early and was re-probed by the
coordinator). Every finding below was reproduced against the
v0.2.0 binary before fixing, with synthetic fixtures only.

## Coverage map

| Surface | How |
|---|---|
| redact/rules | JSON-quoted generic, split/encoded/case evasions, structural headers, private-key bounds, placeholder/exact-tail, encoded hints |
| policy | shell indirection (vars, brace, glob, ANSI-C, flag-attached), wrappers, env/secret-store dumps, destructive breadth, credential-store names |
| hook/state | unknown-tool shapes, session/tool injection into events (held), loop fingerprint variants, shape gate |
| scan/report | duplicate-key recursion effect on scan pins input, prior-round residuals re-checked |
| install/setup/doctor | invalid-UTF8 overwrite, --command charset, nested duplicates, JSON parser strictness, file modes, backup failure, PWD spoof, parent symlink, base-url metadata/plaintext, doctor false-healthy |
| CI/release | permissions, credential persistence, tag checkout, tag/version assert, script interpolation, concurrency, action pinning |
| docs/site | platform claims vs release workflow, install/checksum instructions, allow_paths answer, llms.txt loss statement |

Non-coverage this repetition: macOS/Windows runtime behavior
(CI is the proof path), real Claude Code versions other than
2.1.358, injection quarantine (not built), cost/task-success
benchmarks (unmeasured), demo video, SUPERTOKEN `st-` shape
(unverified, not guessed), action SHA pinning and installer
hash pinning (needs upstream hashes verified, not invented).

## Findings and status

Critical, fixed:

- **RA1-C1** Generic secret in JSON-quoted form leaked through
  the hook (`{"api_key": "..."}`); escaped quotes broke the
  matcher. Fixed in env-assignment/api-key matchers; test
  `reaudit1 json-quoted generic and structural headers`.
- **RA1-C2** Shell indirection read `.env` with total ALLOW:
  variable assignment/expansion, brace expansion, globs
  (`.e*`, `.*`, `*env*`), ANSI-C quoting, flag-attached refs.
  Fixed with candidate resolution; test
  `reaudit1 shell semantics and env dump`.
- **RA1-C3** Environment/secret-store dumps ALLOW (`env`,
  `printenv`, `/proc/*/environ`, Vault/AWS/gcloud/kubectl
  secret reads, clipboard, keychain). Now ask; `/proc/*/environ`
  and shell history deny.
- **RA1-C4** Invalid-UTF8 settings/config overwritten without
  backup, exit 0; doctor called it healthy. Missing vs
  unreadable now distinguished everywhere it writes; refusal
  exit 2, doctor problem.
- **RA1-C5** Release workflow supply chain: write token in
  build jobs, persisted checkout credentials, unpinned
  installers/actions, dispatch building default-branch HEAD
  labelled as any tag, tag interpolated into shell, no
  tag==version assert, no concurrency. Fixed except action
  SHA pinning and installer hash pinning (residual below).

High, fixed:

- **RA1-H1** `init --command` accepted tab and other shell
  bytes, installing an arbitrary command doctor/remove could
  not recognize. Whitelist charset now.
- **RA1-H2** Nested duplicate JSON keys passed doctor/setup;
  last-wins parsers ran the attacker's value. Duplicate check
  is recursive.
- **RA1-H3** Doctor false-healthy: wrong matcher/type, missing
  PostToolUse binary, invalid numbers, unreadable settings.
  All problems now.
- **RA1-H4** JSON parser rewrote control characters to spaces,
  accepted invalid escapes/numbers, rejected surrogate pairs.
  Strict parser; control characters round-trip.
- **RA1-H5** Settings mode widened on write; backup failure
  silently continued. Owner-only writes (0600 or stricter),
  backup failure aborts.
- **RA1-H6** Spoofed `PWD` redirected project init; symlinked
  parent directory followed. PWD validated by directory
  identity; parent symlink refused.
- **RA1-H7** Setup base-url metadata spellings and remote
  plain-http accepted. Normalized host checks, port range,
  http localhost-only.
- **RA1-H8** Redaction evasions: space/tab split (round-3
  residual), percent/entity encoding, uppercase prefix,
  placeholder suffix, exact-tail +1, encoded blob after `=`
  and narrow hint list, Authorization/Cookie/XML/PGP/age/
  xapp- gaps, JWT typ-first. All fixed; tests added.
- **RA1-H9** Credential stores ALLOW in Read: service-account,
  tfstate/tfvars, vault-token, wallets, shadow, history, XDG
  configs, backup spellings. Classify deny/ask.
- **RA1-H10** Destructive ALLOW breadth: shred, dd of=, mkfs,
  docker/kubectl/helm/terraform destroy class, git stash
  clear/branch -D/restore ., chmod 777 non-recursive,
  kill -9 -1, systemctl stop, HTTP DELETE, wrapper-hidden
  rm. All ask.
- **RA1-H11** Private-key matcher quadratic on repeated
  headers and swallowed prose to next quote. Bounded footer,
  body required.
- **RA1-H12** Grep/WebFetch/unknown shapes failed open
  (residual). Shape-preserving redaction for object/array/
  string responses, image payloads excluded.
- **RA1-H13** Docs contradicted release reality: platform
  claims, tarball vs raw binary, whole-file checksum command
  failing single-platform downloads, project allow_paths
  answer, llms.txt loss present-tense. Updated.

Checked and held: event-log escaping of session/tool fields,
plain provider redaction, wrapper deny from prior rounds,
duplicate root keys, strict flags, corrupt-pin refusal,
checksum of local dist artifact, demo isolation limits noted
below.

## Residuals for repetition 2

- Injection quarantine still not built; scan heuristic
  unbenchmarked. Repo description still says "injection
  quarantine" (maintainer edit outside repo files).
- SUPERTOKEN `st-` not redacted (shape unverified).
- Encoded detection one level; comment-split, homoglyph,
  fullwidth, rot13, reversed secrets still pass. Prefix
  attached directly to an identifier (`x<stripe>`) still
  passes.
- Action SHA pinning and Blood installer hash pinning not
  done; Windows installer still fetched from upstream HEAD.
- Loop fingerprint still whitespace-sensitive (variants reset
  the count); budget tokens not USD; report day UTC.
- demo.sh reads the user's real transcripts in its report
  step; benchmark script temp/timeout nits.
- Cost-delta and task-success benchmarks unmeasured; demo
  video absent.

## Fix evidence

- `blood test` 62/62 (56 before + 6 regression tests),
  `blood check` ok, `blood lint` advice only (pre-existing
  class), `blood build` ok, binary 775,872 bytes.
- Real Claude Code 2.1.358 + mock harness: 5/5 PASS.
- Corpus-v1 benchmark re-run (published results.json restored
  unchanged): recall A/B/C 1.0, 0 false positives,
  PostToolUse 256 KiB p50 13.42 ms / p95 15.14 ms,
  PreToolUse 256 KiB p50 14.40 / p95 15.79, scan 50 files
  p50 7.18 ms. One run on a shared VM.
- Runtime probes: invalid-UTF8 init exit 2 with file intact,
  doctor problem; tab --command exit 2; settings and backup
  mode 600 after init; shell/redaction probe tables pass.
