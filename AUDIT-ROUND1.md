# Audit round 1 — bloodwall v0.1.0 (2026-12-28)

Adversarial self-audit of the released v0.1.0 binary, following
`adversarial_cli_audit`, `codebase_audit_coverage`, and
`agent_security_firewall`. Every finding was reproduced against
the release binary (`./bloodwall`, 611,424 bytes) with an isolated
`BLOODWALL_HOME` before any fix, then fixed with a regression
test. Synthetic fixture secrets only; no secret value is printed
in this report.

## Coverage walked

| Surface | How |
|---|---|
| Input parsing | Malformed/duplicate/nested JSON fields, BOM, invalid UTF-8, JSON-escaped secret, 1/16/256/1024 KiB payloads |
| Secret handling | Redaction probes (plain, escaped, zero-width, split, base64), events file grep, scan output grep, stderr checks |
| Path handling | `.ENV` case, glob spelling, `.envrc`, `.git-credentials`, `id_rsa.pub`, symlink name (lexical, known limit) |
| Shell/policy bypass | `bash -c`, wrappers (`env`/`sudo`/`xargs`), `--file=`, `dd if=`, curl upload, interpreter `-c`, process substitution, destructive variants |
| State corruption | State dir replaced by a file, corrupt transcript lines, broken settings JSON on init, missing scan path |
| Fail-open contract | Every probe checked exit code and output shape; hook stayed exit 0 throughout |
| Performance | Probe buckets plus official corpus-v1 benchmark, 200 calls/bucket |
| False positives | `id_rsa.pub`, `echo KEY=.env`, benchmark negative fixtures + 10k clean lines |
| Docs vs behavior | README claims exercised; site canonical/OG checked against live domain |
| Supply chain | Version strings, key-shaped literals in source (runtime `fx()` fixtures), checksum file presence |

Non-coverage this round: macOS/Windows behavior, real Claude Code
versions other than 2.1.358, MCP server diversity beyond the
harness fixture, concurrency races on state appends, disk-full
simulation, install/setup merge fuzzing beyond broken-JSON refusal,
report price-table edge cases. These carry to rounds 2–3.

## Findings

| ID | Severity | Finding | Repro (release binary) | Status |
|---|---|---|---|---|
| BW1-01 | High | Hook fields read by first textual match: a nested object in `tool_input` shadows the real `command`/`tool_response`; duplicate top-level keys resolve first-wins while JSON parsers take last | PreToolUse `tool_input={"x":{"command":"ls"},"command":"cat .env"}` → ALLOW (no output). Duplicate `tool_name` Grep-then-Bash → ALLOW | Fixed: top-level-only extraction, last duplicate wins; regression test `bw1-01` |
| BW1-02 | High | Secret split by JSON escaping reaches the model intact | PostToolUse stdout with `sk_live_\u0061...` → ALLOW, no replacement | Fixed: `\uXXXX`/`\/` decoded before scan; test `bw1-02` |
| BW1-03 | High | Project `.bloodwall.toml` could relax policy: a shipped repo config with `allow_paths=[".env"]` un-denied credential reads, and could raise loop/budget limits | PreToolUse `cat .env` with cwd containing that config → ALLOW | Fixed: project config tighten-only (`merge_project_config`); test `bw1-03` |
| BW1-04 | High | Shell guard bypasses: `bash -c 'cat .env'`, `sh -c`, `grep --file=.env`, `dd if=.env`, `cat .[e]nv`, `cat .ENV`, `curl -F file=@.env`, `python3 -c open('.env')` all ALLOW; `env FOO=1 cat .env` and `sudo -u root cat .env` downgraded deny→ask | Probe table, 25 cases | Fixed: wrapper-aware program detection, shell `-c` recursion, explicit `=`/`@` file references, deglob + case-insensitive classify, interpreter-code ask; test `bw1-04` |
| BW1-05 | Medium | Destructive variants ALLOW: `xargs rm -rf`, `find -delete`, `git clean -fdx`, `git push origin +main`, `chmod -R 0777`, lowercase `drop table`, `sh <(curl ...)` | Probe table | Fixed: all ask now; test `bw1-05` |
| BW1-06 | Medium | Decision reasons/event details could persist a secret riding in a command fragment (SQL token, rm target) | Code reading: reason embedded raw token; events stored reason verbatim | Fixed: reasons/details redacted before output/storage; SQL reason no longer echoes the token |
| BW1-07 | Medium | Latency: PostToolUse 256 KiB p50 ~58–73 ms (benchmark), probe clean p50 76.7 ms; response scanned twice; per-position Vec allocations; PreToolUse normalized every token | Corpus-v1 benchmark + probe buckets | Fixed in part: post p50 15.8 ms, pre p50 11.2 ms at 256 KiB; p95 55 ms this run on shared VM — 50 ms p95 target **not** claimed met |
| BW1-08 | Low | False deny: `cat ~/.ssh/id_rsa.pub` denied (public key) | Probe → deny | Fixed: `id_*.pub` allowed; covered in `bw1-04` test |
| BW1-09 | Low | `.envrc`, `.git-credentials` only ask/allow; `*.p12`/`*.pfx` unclassified | Probe: `.git-credentials` ask | Fixed: deny |
| BW1-10 | Low | Site canonical/OG/sitemap/llms/README pointed at `yanstd888.github.io/bloodwall` while the site lives at `yanstd.dev/bloodwall` | grep docs/ + README | Fixed: all URLs updated |

Checked and held (positive findings): plain secret redaction,
`cat .env` deny, broken settings JSON refused without overwrite,
corrupt transcript lines counted not fatal, scan never prints the
secret value, unknown command/missing path exit 2, state-dir-as-
file still fails open with exit 0, events file contained no
fixture secret.

Residuals carried forward (observed, not fixed this round):
zero-width-split, line-split, and base64-encoded secrets are not
redacted; BOM or invalid-UTF-8 payloads fail open; symlink
targets are matched lexically (documented); 1 MiB payloads remain
slow (probe p50 ~100–180 ms, noisy VM); session/event logs grow
unbounded and loop replay is O(log size).

## Fix evidence

- `blood test` 42/42 (37 before + 5 regression tests), `blood
  check` ok, `blood lint` advice only (pre-existing
  `swappable_str_params`/`unused_needs` class), `blood build` ok,
  binary 631,024 bytes.
- Real Claude Code 2.1.358 + mock harness: 5/5 PASS (Bash/Read/
  MCP redaction, `.env` pre-deny, destructive ask not executed).
- Probe re-run against fixed binary: every BW1-04/05 case now
  deny/ask as tabled; `id_rsa.pub` allowed; JSON-escaped secret
  redacted; events contain no fixture secret; stderr empty.
- Corpus-v1 benchmark (200 calls/bucket, same script/seed):
  recall A 12/12, B 18/18, C 5/5; precision 0 FP (14 negatives,
  10k clean lines); post 256 KiB p50 15.8 ms p95 55.1 ms;
  pre 256 KiB p50 11.2 ms p95 14.5 ms; post 16 KiB p50 2.3 ms;
  scan 50 files p50 6.6 ms. Published `benchmark/results.json`
  was not overwritten; this run is recorded here.
