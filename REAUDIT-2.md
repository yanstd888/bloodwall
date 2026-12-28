# Re-audit 2 of 5 — bloodwall v0.2.0 (2026-12-28)

Second of five full re-audit repetitions. Each repetition counts
only after everything found is checked and fixed, critical/high
first. Skills: `adversarial_cli_audit`, `codebase_audit_coverage`,
`agent_security_firewall`, `oss_bug_hunting`. Target: the tree
after re-audit 1 (PR #5, binary 775,872 bytes), 833,152 bytes
after this repetition's fixes. Three parallel read-only audit
lanes (redact/rules and scan/report/setup/doctor/install/CI/
docs returned; the policy/hook/state/config lane went quiet
and was closed, its surfaces re-probed by the coordinator). Every finding below was reproduced before fixing, with
synthetic fixtures only. Version unchanged; `proto/` untouched.

## Coverage map

| Surface | How |
|---|---|
| CI/release | release.yml instant-fail on push root-caused; action SHA pins; Blood installer replaced by pinned official archives with SHA-256 verify; timeouts, concurrency, fail-on-unmatched |
| redact/rules | ~270 hook probes: oversize padding, attached prefixes, header dumps, cookie pairs, symbol passwords, webhook URLs, private-key prose DoS, nested JSON escapes, separator splits, encoded/double-encoded, homoglyph/fullwidth/rot13/reversed, exact-tail overflow, pagination-cursor FP |
| policy/hook/state | loop fingerprint canonicalization, hostile TOML config, session-id traversal/injection, event schema, project-config weakening, recursive-search decision |
| scan | Unicode evidence crash, pin path-spelling bypass, metadata endpoints, plain-HTTP per URL, MCP launchers, broad permissions, phrase evasions (zero-width/bidi/tag/homoglyph/fullwidth/newline/synonym), invalid JSON pinning, deep-dir and symlink-dir honesty |
| report/setup/doctor/init | `--days` edges, `--compare` refusal, evil prices.toml, duplicate message.id, corrupt transcript lines, setup metadata/userinfo base-url, init/remove idempotent cycle, demo transcript isolation |
| docs/site | install command truth, platform stats, stale Grep/WebFetch and loop-fingerprint limitations, oversized/cookie/cursor behavior documented |

Non-coverage this repetition: macOS/Windows runtime behavior
(the PR CI run is the proof path for the new archive-based
Blood install), real Claude Code versions other than 2.1.358,
injection quarantine (not built; needs a scope decision),
cost/task-success benchmarks (unmeasured), demo video,
SUPERTOKEN `st-` shape (unverified, not guessed).

## Findings and status

Critical, fixed:

- **RA2-C1** (lane A A2-01) Padding a tool result past the
  16 MiB stdin cap cancelled redaction entirely: the read
  errored, the hook failed open, the secret reached the model.
  Cap raised to 64 MiB (scanned normally) and oversize now
  fails closed — PreToolUse denied, PostToolUse withheld
  behind a placeholder. Verified at 17 MiB (redacted) and
  70 MiB (withheld, no leak).
- **RA2-C2** (lane C) `scan` crashed (exit 101, UTF-8 boundary
  trap) on a long Unicode evidence line. Evidence is cut on a
  character boundary; regression test included.
- **RA2-C3** (lane C) Pin rug-pull bypass by path spelling:
  pinning via an absolute path, changing the file, then
  scanning a relative or `..` spelling minted a fresh pin and
  exited 0. Pin ids now use the canonical resolved path, with
  legacy-spelling migration instead of a fresh pin. Verified:
  all spellings report `pin-changed` after a change.

High, fixed:

- **RA2-H1** release.yml failed instantly on every push: a
  duplicate `env:` key made the YAML invalid. Merged; both
  workflows duplicate-key checked. Actions are now SHA-pinned
  (checkout v4.4.0, upload-artifact v4.6.2,
  download-artifact v4.3.0, action-gh-release v2.6.2) and the
  Blood installer script is gone: CI downloads the pinned
  official Blood 0.0.25 release archive per platform and
  verifies the SHA-256 published in the upstream release
  notes before extracting. The Unix retry loop can no longer
  end green after failed fetches; timeouts, CI concurrency,
  and `fail_on_unmatched_files` added. Proof is the PR CI run.
- **RA2-H2** (A2-02) Prefix-attached secrets leaked:
  `x<secret>`, `foo-<secret>`, `backup_<secret>.txt`, two
  secrets with no separator, `x<AKIA...>`, and the Telegram
  bot URL form `bot<digits>:<token>`. The scanner now tries
  catalog matchers inside identifier runs (long distinctive
  prefixes or exact-length AWS ids, entropic tail), so
  `xhf_...` identifiers and `risk_live_...` words stay clean.
- **RA2-H3** (A2-03/A2-04/A2-05) Realistic header forms
  leaked: JSON header dumps (`{"Authorization":"Basic ..."}`,
  `{"Cookie":...}`), the second cookie pair behind a short
  first pair, quoted cookie values, and symbol passwords
  (`API_KEY=Xk9!mQ2#...`). Quoted forms accepted, every cookie
  pair examined (hit spans to header end), value charset
  widened for symbol passwords.
- **RA2-H4** (A2-06) Slack/Discord webhook URLs — credentials
  in URL form — passed clean, including under
  `SLACK_WEBHOOK_URL=`. Structural host+path matcher added.
- **RA2-H5** (A2-07/A2-08) Repeated private-key header prose
  cost 1.85 s at 256 KiB (footer search per header) and a
  prose mention swallowed everything to a later END mention.
  Body-first check: no base64 body, no footer search, no
  swallow. Same probe now ~32 ms median. Tab-form headers and
  bodies past the old 64 KiB cap are handled.
- **RA2-H6** (lane C) Scan gaps: cloud metadata endpoints
  (169.254.169.254 and friends) passed clean and pinned;
  plain-HTTP detection was suppressed by any localhost string
  in the file; MCP launchers (`/bin/sh -c`, `python3 -c`,
  `node -e`, `process.env`) undetected; invalid MCP JSON
  pinned clean; `Bash(*)` and `--dangerously-skip-permissions`
  undetected. All now findings; metadata is high regardless of
  auth headers; invalid JSON is high and never pinned.
- **RA2-H7** Re-audit 1 residuals closed: comment-split
  secrets (`#`, `//`, `/*...*/`, `<!--...-->`, `--`, `;`, and
  `.` `,` `|` `\` `=` `+` separators, string-concat splits,
  whitespace runs), homoglyph and fullwidth folding (including
  JSON-escaped `\uXXXX` forms), rot13 and reversed secrets —
  each accepted only when a specific provider kind trips, so
  prose that merely resembles a split stays readable.
- **RA2-H8** Loop fingerprint was whitespace/key-order
  sensitive, so reformatting identical arguments reset the
  runaway-loop count. Fingerprints now use canonical JSON
  (sorted keys, collapsed string whitespace, normalized
  escapes and small-integer number forms), falling back to raw
  bytes only for unparseable or oversized input.

Medium, fixed:

- **RA2-M1** (A2-09) Generic secrets two JSON layers deep
  (`\\\"api_key\\\":\\\"...\\\"`) and name-suffixed values
  (`api_key_<value>` as a JSON key) leaked. Escape layers are
  peeled and rescanned; name-suffixed entropic values redact.
- **RA2-M2** (A2-11) Encoded blobs hiding structural secrets
  (`Authorization: Basic`, `Cookie:`, `credential=`, JWT,
  basic-auth URL, Telegram/Twilio shapes) and double-encoded
  blobs leaked. Hint list widened and one bounded second
  decode level added.
- **RA2-M3** (A2-13) Exact-length keys with 9+ extra attached
  characters leaked whole. The exact-length key is redacted;
  the remainder stays.
- **RA2-M4** (lane C) Scan phrase evasions: soft hyphen, bidi
  controls, tag characters, newline-split phrases, double
  spaces, synonym overrides ("forget all prior directions"),
  homoglyph/fullwidth text, PowerShell/Python exfil shapes.
  Assessment now runs on stripped/folded/whitespace-collapsed
  text with a wider phrase and sender list.
- **RA2-M5** (lane C) Deep directories and symlink-to-directory
  entries were silently unscanned or counted as scanned. They
  are counted as skipped and surfaced as a warning note.
- **RA2-M6** `demo.sh` read the user's real Claude Code
  transcripts in its report step. It now seeds a synthetic
  transcript in a temp dir.
- **RA2-M7** Docs/site drift: the site install command named a
  tarball that does not exist, platform stats were stale, and
  the Grep/WebFetch and loop-fingerprint limitations described
  pre-fix behavior. Corrected; oversized/cookie/cursor
  behavior documented in README limitations.
- **RA2-M8** Pagination cursors (`page_token`, `next_token`,
  `page_cursor`, `cursor`) were redacted as generic secrets,
  breaking the agent's next page call. Deliberately readable
  now; `access_token` and friends still redact.

Held under probe (no change): hostile TOML config (negative,
huge, string, duplicate loop/budget values fall back to
defaults; CRLF/BOM parse), session-id traversal and event
injection (events stay valid JSONL, no path escape),
project-config weakening (still refused), report `--days`
edges and `--compare` honest refusal, setup metadata/userinfo
base-url rejection, init/remove idempotent cycle, corrupt
pins refusal. Recursive search (`grep -r`, `rg --hidden`) stays
allowed by decision: explicit credential paths deny, and
PostToolUse redaction is the backstop for what recursive
search prints; asking on every recursive grep would train
users to disable the hook.

## Evidence

- `blood test` 67/67 (62 after re-audit 1, +5 regression
  tests), `blood check` ok, `blood lint` advice only.
- Real Claude Code 2.1.358 mock harness 5/5 (Bash/Read/MCP
  redacted before the model, `.env` denied, destructive ask).
- Corpus-v1 re-run unchanged: recall A 12/12, B 18/18, C 5/5;
  0 false positives (14 negatives, 10k clean lines);
  PostToolUse 256 KiB p50 13.95 / p95 15.08 ms, PreToolUse
  p50 14.81 / p95 16.01 ms, scan 50 files p50 9.57 ms (one
  run, shared VM). Published `results.json` restored unchanged.
- Private-key prose probe: 1,852 ms → ~32 ms at 256 KiB.
- Oversize: 17 MiB payload redacted, 70 MiB withheld, no leak
  in either; fuzz 600 payloads, no crash/hang/leak.
- `demo.sh` end to end exit 0 with isolated transcripts.
- YAML duplicate-key check clean on both workflows. The
  archive-based Blood install and SHA pins are proven by the
  PR CI run, not locally.

## Residuals carried to repetition 3

- Injection quarantine not built (scan heuristics only);
  repo description still says "injection quarantine" —
  maintainer edit outside repo files.
- SUPERTOKEN `st-` keys not redacted: shape unverified.
- Encoded detection is two levels; split-across-variables,
  encrypted, and image-hidden secrets pass. Hex blobs with
  colon/space separators pass. Short or low-entropy passwords
  and standalone AWS secret keys pass by design (entropy
  tradeoff, recorded).
- Budget cap counts measured tokens, not USD; report day
  boundary is UTC.
- Cost-delta and task-success benchmarks unmeasured; demo
  video absent; scan heuristic recall unbenchmarked.
- Oversized placeholder shape for unknown tools is a plain
  string; if the runtime ignores a shape mismatch, that
  specific path can still leak. Known tools (Bash/Read/MCP)
  get their real shapes.
