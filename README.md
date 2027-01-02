![bloodwall](assets/banner.png)

**🇬🇧 English** | [🇮🇩 Bahasa Indonesia](README.id.md) | [🇮🇳 हिन्दी](README.hi.md) | [🇨🇳 简体中文](README.zh-CN.md) | [🇧🇷 Português](README.pt-BR.md) | [🇯🇵 日本語](README.ja.md) | [🇪🇸 Español](README.es.md) | [🇫🇷 Français](README.fr.md) | [🇩🇪 Deutsch](README.de.md) | [🇷🇺 Русский](README.ru.md) | [🇰🇷 한국어](README.ko.md) | [🇸🇦 العربية](README.ar.md) | [🇧🇩 বাংলা](README.bn.md) | [🇵🇰 اردو](README.ur.md) | [🇹🇷 Türkçe](README.tr.md) | [🇻🇳 Tiếng Việt](README.vi.md) | [🇮🇹 Italiano](README.it.md) | [🇺🇦 Українська](README.uk.md) | [🇵🇱 Polski](README.pl.md) | [🇳🇱 Nederlands](README.nl.md)

# bloodwall

[![Release](https://img.shields.io/github/v/release/yanstd888/bloodwall)](https://github.com/yanstd888/bloodwall/releases) [![License: MIT](https://img.shields.io/badge/license-MIT-red.svg)](LICENSE) [![CI](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml) [![Harness](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml)

Website: [yanstd.dev/bloodwall](https://yanstd.dev/bloodwall/)

**bloodwall is an agent security firewall for Claude Code hooks** —
the firewall between your coding agent and the model. Written in
the [Blood programming language](https://github.com/anomalyco/blood),
it combines secret redaction, a credential guard, MCP security
scanning, and a token cost guard in one local binary.

Think of it as a checkpoint on every tool call. On the way in,
bloodwall can refuse a read of `.env`, stop a destructive command
for approval, or ask before the agent installs a package it just
named. On the way out, it scrubs API keys and tokens from Bash,
Read, and MCP output, replacing them in the exact JSON shape the
runtime sent, so a matched key does not reach the model in
its original form. Redaction is pattern-based, not a guarantee:
failed tool output cannot be rewritten and some key shapes are
not covered yet (see [Honest limitations](#honest-limitations-prompt-injection-budget-latency)). Everything
runs on your machine: there is no account to create, nothing is
phoned home, and this build contains no network code at all.

**Claude Code first, OpenCode and Codex via adapters.** The hook
contract is proven on Claude Code; OpenCode (`adapters/opencode/`)
and Codex (`adapters/codex/`) run the same engine, each verified
against its real runtime with a local mock provider. A Cursor
adapter prototype (`adapters/cursor/`) is mock-verified only, not
yet against a real Cursor install. Other agents are not supported
yet (see FAQ).

> Status: **v0.3.5** (2027-01-01). Guard release: outbound
> secret guard, loop-cycle detection, `explain`/`verify`,
> Blood-manifest and skill-bundle audits, session guards,
> persistence-write and new-dependency install guards, on
> top of v0.3.4. The v0.3.5 binary is covered by 190 package tests;
> verify corpus 54 cases. Main (unreleased) is at 200
> tests; verify corpus 105 cases.
> `bloodwall version` reports `0.3.5`.
> Building from source needs Blood 0.0.30 and Clang 16+ (Clang 18+ on Linux arm64, or Apple Clang 17+ on macOS arm64).
> Unreleased on main (not in the v0.3.5 binary): Blood
> 0.0.30 toolchain, `blood update`/`blood rewrite --apply`
> ask-first gate, MCP launch-surface audit (mutable tags,
> Docker digest, broad roots, secret-env piles), stale
> line-addressed in-place edit ask (`sed -i '5d'`,
> `perl -i` with a `$. == N` condition; content-addressed
> `sed -i 's/old/new/'` passes), self-truncation deny
> (`cat f > f`; append and different files pass), and
> `scan --ci` Blood-version vs `package.blood` toolchain
> pin mismatch (heuristic), and a secret-printing command
> guard: `terraform output -json`, `gh auth token`,
> `docker inspect`, `kubectl config view --raw`, cloud
> token-print commands and secret-manager reads ask first
> (plain `terraform output`, `docker ps`, `kubectl get
> pods` pass), indirect-script guards (writing or
> running a local script that references a credential
> path asks; julia/Rscript/tsx/swift/osascript inline
> code and awk getline judged; split-concatenated paths
> caught), recursive-sweep asks (`grep -r .`,
> `rg --hidden .`, `tar -cf out.tar .`, `git add -A`,
> `git commit -am`; scoped subtrees pass), NotebookEdit
> `notebook_path` credential ask, relative
> `BLOODWALL_HOME` rejected, and a many-secret
> redaction fix (1 MiB env dump ~1.8 s -> ~0.17 s p50
> on the audit VM).

| Platform | Verification |
|---|---|
| Linux x86_64 | Real Claude Code 2.1.358 against a local mock Anthropic server |
| Linux arm64 | Build, test, and smoke-run green in CI |
| macOS arm64 | Build, test, and smoke-run green in CI |
| Windows x86_64 | Build, test, and smoke-run green in CI (Blood calls the Windows target experimental upstream) |

Release binaries are those CI artifacts.

## Contents

- [See it work](#see-it-work)
- [Install](#install)
- [What it does](#what-it-does-secret-redaction-credential-guard-mcp-scan)
- [How it works](#how-the-claude-code-hook-firewall-works)
- [Honest limitations](#honest-limitations-prompt-injection-budget-latency)
- [Configuration](#configuration)
- [Setup presets](#setup-presets)
- [FAQ](#faq)
- [Contributing](#contributing)

## See it work

![bloodwall demo](assets/demo.gif)

`./demo.sh` runs the whole flow on synthetic fixtures in a few
seconds (POSIX shell; on Windows, pipe the example below into
`bloodwall.exe hook` instead). The core moment:

<details>
<summary>The raw hook exchange (for the curious)</summary>

```text
$ echo '{"hook_event_name":"PostToolUse","tool_name":"Bash","tool_response":{"stdout":"API_KEY: Xk9mQ2wZ8rT5vN3bY7cL4dF6 done","stderr":"","interrupted":false,"isImage":false,"noOutputExpected":false}}' | bloodwall hook
{"hookSpecificOutput":{"hookEventName":"PostToolUse","additionalContext":"bloodwall redacted 1 secret(s) from this tool output before you read it: generic-secret. ...","updatedToolOutput":{"stdout":"API_KEY: [bloodwall: redacted generic-secret] done", ...}}}
```

</details>

That replacement is the whole trick, and it is also the constraint: the shape must match what the agent runtime sent, byte for byte in structure, or Claude Code ignores it and the model reads the original; which is why every supported shape is backed by a recorded real payload rather than documentation alone, and why unknown plain shapes are redacted shape-preserving, and only
shapes bloodwall cannot safely rewrite (image payloads) pass
through; oversized payloads are withheld, not passed.

## Install

Linux/macOS, one line. The script downloads the release
binary for your platform, verifies it against the release
`SHA256SUMS.txt` (a mismatch installs nothing), and puts it
in `~/.local/bin/bloodwall`. Read it before piping it into a
shell; that advice applies to every installer, this one
included. It lives in this repo as `install.sh`, and the
pinned-version form is `sh install.sh v0.3.5`. To upgrade,
re-run the installer; it replaces the binary in place and
leaves your hooks and config alone. Add `--init`
if you also want it to merge the hooks and run `doctor`.

```sh
curl -fsSL https://raw.githubusercontent.com/yanstd888/bloodwall/main/install.sh | sh
bloodwall init    # merges hooks into Claude Code settings, with backup
bloodwall doctor  # check everything is wired up (also prunes expired state)
```

Windows (PowerShell): `install.ps1` in this repo does the
same into `%LOCALAPPDATA%\Programs\bloodwall`, checksum
first. Download it, read it, then `.\install.ps1`.

Prefer doing it by hand? Download the binary for your
platform (`linux-x86_64`,
`linux-arm64`, `macos-arm64`, or `windows-x86_64.exe`) plus
`SHA256SUMS.txt` from the release page. Verify the one file
you downloaded. Releases from v0.3.1 on also carry a GitHub
build-provenance attestation for each binary; with the GitHub
CLI installed, check where the file was built before running
it:

```sh
gh attestation verify bloodwall-v0.3.5-linux-x86_64 --repo yanstd888/bloodwall
```

Then move it onto your `PATH` under the plain name
`bloodwall` (so `init` records that stable name in your hook
settings, not the versioned download filename), then install
the hook.

Linux:

```sh
grep 'bloodwall-v0.3.5-linux-x86_64$' SHA256SUMS.txt | sha256sum -c -
chmod +x bloodwall-v0.3.5-linux-x86_64
mkdir -p ~/.local/bin
mv bloodwall-v0.3.5-linux-x86_64 ~/.local/bin/bloodwall
bloodwall init    # merges hooks into Claude Code settings, with backup
bloodwall doctor  # check everything is wired up (also prunes expired state)
```

macOS (same flow, `shasum` instead of `sha256sum`):

```sh
grep 'bloodwall-v0.3.5-macos-arm64$' SHA256SUMS.txt | shasum -a 256 -c -
chmod +x bloodwall-v0.3.5-macos-arm64
mkdir -p ~/.local/bin
mv bloodwall-v0.3.5-macos-arm64 ~/.local/bin/bloodwall
bloodwall init && bloodwall doctor
```

Windows (PowerShell; compare the printed hash with the
`bloodwall-v0.3.5-windows-x86_64.exe` line in `SHA256SUMS.txt`,
then rename the file to `bloodwall.exe` in a folder on your
`PATH`):

```powershell
(Get-FileHash .\bloodwall-v0.3.5-windows-x86_64.exe -Algorithm SHA256).Hash
Move-Item .\bloodwall-v0.3.5-windows-x86_64.exe $env:USERPROFILE\bin\bloodwall.exe
bloodwall init; bloodwall doctor
```

If `~/.local/bin` (or your Windows folder) is not on `PATH`
yet, add it first, or run `init` with the full path to the
renamed binary.

All builds use a generic CPU floor, so older x86_64 and arm64
machines are not locked out by an AVX2 or Graviton2 requirement.
Windows handles `%USERPROFILE%` home resolution, backslash
credential paths, and `bloodwall.exe` hook entries.

`init` is idempotent, leaves your other hooks alone, and refuses
invalid JSON settings instead of overwriting them.
`bloodwall init --remove` uninstalls only bloodwall's entries.
From source: `blood test && BLOOD_CPU=generic blood build -o bloodwall`
(the generic CPU floor the release binaries use; without it
the build may require a newer CPU than the machine you copy
it to).

## What it does: secret redaction, credential guard, MCP scan

**Redaction.** Ruleset v1 covers AI-provider keys (Anthropic,
OpenAI, OpenRouter, Groq, Google, Hugging Face, xAI, Replicate,
Fireworks), dev/infra tokens (GitHub, GitLab, npm, PyPI, AWS,
Stripe, Slack, SendGrid, Twilio, Telegram, Shopify, DigitalOcean,
webhook secrets), and structural cases: private-key blocks, JWTs,
connection-string passwords, bearer headers, high-entropy env
assignments. Publishable keys and identifiers like `hf_model_name`
stay untouched. On the frozen synthetic corpus, recall was
35/35 across tiers with 0 false positives per 10k clean lines;
see [BENCHMARK.md](BENCHMARK.md) for what that does and does not
prove.

**Guard before execution.** Reading `.env*` (except
`.env.example`), `~/.ssh/`, `~/.aws/credentials`, `*.pem`, `id_*`,
or known token stores is denied through both the Read tool and
obvious shell reads. Destructive commands ask first: recursive
delete outside build directories, `git reset --hard`,
`git push --force` (not `--force-with-lease`), recursive
`chmod 777`, destructive SQL, piping a download into a shell. A command
bloodwall cannot tokenize with confidence asks instead of running
unseen. Unreleased on main (not in v0.3.5): a line-addressed
in-place edit asks first (`sed -i '5d'`, `sed -i '3,7d'`,
`perl -i` conditioned on `$. == N`), because remembered line
numbers go stale silently when the file changed since the
read, while content-addressed edits (`sed -i 's/old/new/'`,
`sed -i '/old/d'`) and non-in-place `sed '5d'` pass; and a
self-truncating redirect is denied (`cat f > f`, `sort f > f`,
`> f < f` — the shell empties the file before reading it;
write a temp file and `mv` it over instead), while `>>`
append and different input/output files pass. The same tool with identical arguments more than 4 times
without a changed result is stopped as a loop. An optional budget
cap in measured tokens, or in USD at rates from your own dated
`prices.toml`, warns at 80% and denies past your cap; no cap is
set by default. A USD cap is enforced only when every model's
usage in the session can be priced by usage date (below) —
otherwise it is reported as not enforced, never priced by
guesswork.

**Outbound secret guard.** Redaction stops a secret reaching
the model; the outbound layer stops the agent putting one
back: writing a literal secret into a file (Write/Edit/
apply_patch) is denied, sending one through a network command
(curl/wget/ssh/rsync and friends) is denied, and a secret in
WebFetch/MCP arguments asks first. Env-var references and
placeholders pass; writing to a credential file such as
`.env` still only asks, because that is the file's purpose.
Loop detection also catches A-B-A-B oscillation, not just
identical repeats. `bloodwall explain -- rm -rf src` prints
the decision, rule kind, and a safer alternative without
executing anything; `bloodwall verify` runs the built-in
guard corpus (54 attack + clean cases in v0.3.5, 105 on
main, including
apply_patch/WebFetch/NotebookEdit/unparseable-command and
persistence-write cases) through the same
decisions. How this compares with destructive_command_guard,
Guardrails AI, caveman, and headroom — including where they
are stronger — is in [COMPARISON.md](COMPARISON.md).

**Session-level guards.** After a session both reads private
data and receives injection-flagged content, outbound calls
(WebFetch, MCP, network commands) are denied — the
lethal-trifecta exfiltration shape. A destructive-command ask
first saves a bounded worktree snapshot under
`~/.bloodwall/snapshots/` (credential names skipped; a file
copy, not a git stash). `init` also installs a
UserPromptSubmit hook that blocks a pasted literal secret
before it lands in a transcript. `blood pkg add` and
`blood toolchain install` ask first, since Blood has no
central registry. `bloodwall scan --cap-diff OLD NEW` lists
capabilities a manifest update adds; `doctor` checks the
manifest toolchain pin. MCP scan also joins tool descriptions (split-payload scan)
to catch instruction phrases split across them. Instruction
files (AGENTS/CLAUDE/GEMINI/cursor rules/agent settings) get
an integrity audit in the same scan: hidden unicode (bidi/tag/
zero-width), sandbox/approval disabling, base-URL redirection
away from official endpoints, and dangerous hook/MCP shapes.
`scan --false-green [PATH...]` is a heuristic static audit of
test weakening (test files without tests or assertions,
skip/xfail/todo, `exit(0)` in tests, unclaimed `.blood` test
batches outside `src/`, tautological assertions) and
`scan --ci [PATH...]` a heuristic GitHub Actions lint
(`pull_request_target`/`workflow_run` checking out PR code,
event title/body/head_ref interpolated into `run:`,
`permissions: write-all`, actions pinned to tags/branches
instead of full SHAs, `secrets: inherit`, stale Blood cache
paths, toolchain cache/download without pin/checksum; on
main, also Blood version references that differ from the
sibling `package.blood` toolchain pin, heuristic). Both
are labelled heuristic, write no pins or state, support
`--json`, and exit 1 on medium-or-higher findings or when
nothing was scanned. `doctor` now also validates the
UserPromptSubmit hook binary, flags unknown config
keys/sections, reads the project `.bloodwall.toml`
(tighten-only; ignored keys named), and reports dedup-store
status (mode, blocks, bytes, hash verification). `explain`
states that stateful guards (loop/budget/trifecta incl. its
persistence deny, skill-bundle pin state, snapshot) and
config are not evaluated, and warns on unknown tools.
Shell completions (bash/zsh/fish/powershell) cover the same
flags. `scan --skills [PATH...]` heuristically audits whole
skill bundles (SKILL.md plus every script, `node_modules`
read, symlinks judged by resolved target) and hash-pins each
bundle as one unit; the hook asks before running a script
from a bundle that is unpinned, changed since its pin, or
carrying high audit findings, and a first-seen bundle with
high findings is never pinned. Persistence writes (agent
memory/instructions/settings, shell rc files, git
config/hooks) ask first; hook-install, non-official
base-URL, or sandbox/approval-off content in them is denied,
as is any persistence write while the lethal trifecta is
armed. `scan --as-consumer [PATH...]` heuristically compares
`pub fn` needs against manifest caps per cap and names the
`allow_ffi` edge. A new-dependency install guard asks
before an agent installs a registry/URL package it named
(npm/pnpm/yarn/bun/npx, pip/uv/poetry/pdm/pipx, cargo, go,
gem, composer) or edits dependency declarations in a
manifest, because hallucinated package names get registered
by attackers (slopsquatting); frozen/lockfile installs,
local paths, and packages already in a local lockfile pass,
and bloodwall has no network to verify existence, so the
ask is the check. Explicit `git add`/`commit` of a
credential file is denied. `[guard] install = "off"` in
user config disables the install ask. All heuristic,
nothing executed. Suite: 190 tests in v0.3.5, 200 on main.

**Scan and report.** `bloodwall scan` checks MCP configs,
`SKILL.md`, `AGENTS.md`, agent settings, and Blood packages
(`package.blood` / `workspace.blood` / `.blood` sources: missing
`caps` — omitted caps allow all host access locally in Blood —
broad Net/Process/Db caps and Grants, unpinned or branch-pinned
Git deps, `allow_ffi`/`allow_callbacks`, unaudited crypto/TLS
deps, early MCP-suite deps, unpinned toolchain, `std.Unsafe` /
FFI in sources) before install:
embedded secrets (kind and location, never the value),
instruction-override text, credential requests, likely
exfiltration, download-to-shell, hidden zero-width instructions,
broad permissions, remote MCP without visible auth. Clean items
are hash-pinned; a changed description later is a high
`pin-changed` finding, and `--accept-pins` is the only way to
approve it. Retargeting a pinned symlink counts too. A binary
file pinned by an older version from its lossy text (before
exact-byte pins) is also a `pin-changed` finding, not a silent
upgrade: its exact bytes were never approved, so review it and
re-run with `--accept-pins` to upgrade the pin.
`bloodwall report` aggregates measured tokens per
model and cache class from Claude Code transcripts plus
guard-event counts. Cost appears only from a dated price table
you supply (`~/.bloodwall/prices.toml`); otherwise the report
shows tokens and says so. Pricing is per usage date: each
day's usage takes the latest row whose `effective_from` is on
or before that day, so adding a newer row never reprices older
usage at today's rate. Usage before the first row, or without
a timestamp, is cost-unknown rather than priced at the newest
row. Day boundaries are UTC by default; `report --tz +7` (or
`report.tz_offset_hours = +7` in config) moves them to your
local day, labeled in the output; the usage date follows the
same boundary.

**Reversible dedup (opt-in, off by default).** In your own config
(`~/.bloodwall/config.toml`), set:

```toml
[hook]
dedup_mode = "on"
```

With dedup enabled, a large block in tool output — a blank-line-separated paragraph of at least
1024 bytes — passes in full the first time and its redacted
text is stored locally by hash under `~/.bloodwall/dedup/`
(owner-only). A later identical block, in the same or a later
output, is replaced with a short
`[bloodwall dedup: repeated block <hash> ...]` reference, and
`bloodwall recall <hash>` prints the stored redacted original
exactly. Only redacted text is stored, so recall cannot
resurrect a secret; flagged injection-like output is never
deduped; a project `.bloodwall.toml` can neither enable nor
disable it. Exact repeats only: a block changed by one
character, a small repeat, or a unique block saves nothing and
unique large blocks still cost store disk. The store is not
pruned by `state.retention_days` (a reference already shown
must stay recallable); delete `~/.bloodwall/dedup/` to clear
it. Measured on the synthetic corpus in
`benchmark/dedup_corpus.py` (model-visible bytes, not tokens;
full table in `BENCHMARK.md`): reruns whose large paragraphs
stay byte-identical save 65–76% (8 KiB read x5: 76.2%; build
log x6: 73.3%; pytest x6: 67.2%; crash stack x5: 65.7%), and
one mixed 40-call session saved 45,860 of 161,371 bytes
(28.4%) while storing 100,920 bytes. The realistic loss is
the near-repeat — `go test -v` duration jitter or a log
timestamped on every line changes bytes inside every large
paragraph, so ~99%-identical output saves exactly 0 and every
variant is still stored, as is every unique large block
(20 unique 5 KiB reads: 0 saved, 103,240 bytes stored).
Recalling half the references in the mixed session still nets
+20,602 bytes; recalling all of them nets −4,656 (break-even
recall rate 0.91, recall-call overhead excluded). That is why
dedup stays **off by default**: the saving is concentrated in
repeat-heavy work, while the disk and retention cost is paid
by everyone, and real-session repeat/recall rates are still
unmeasured. Turn it on if you rerun the same build, test, or
read with stable large paragraphs. No savings percentage for
real sessions is claimed.

## How the Claude Code hook firewall works

bloodwall is a hook, not a proxy. Claude Code calls it before and
after each tool; it answers with a decision or a same-shape
replacement. By default it fails open (exit 0, no output) on
anything clean, malformed, or unknown, with two deliberate
exceptions: payloads over 64 MiB are withheld instead of passing
unscanned, and the opt-in `fail_closed = true` config makes
malformed payloads block instead of pass. Blood is pre-alpha and its TLS and
crypto are unaudited, so bloodwall never terminates TLS and never
holds your API keys. Gateway routing belongs to a local gateway
such as [9RouterX](https://github.com/yanstd888/9routerx);
bloodwall guards what the model reads and what may run next.
State lives in `~/.bloodwall/` (config, `events.jsonl` without
secrets, `pins.json`); `BLOODWALL_HOME` overrides it. Guard
events and per-session loop logs older than
`state.retention_days` (default 30) are pruned automatically:
the hook prunes at most once a day, `init` (install only) and
`doctor` prune on every run and report the counts. Set
`retention_days = 0` in your own config to keep everything;
a project `.bloodwall.toml` cannot change retention in either
direction, so a cloned repo can neither keep your guard
history forever nor wipe it. Pruning never touches config,
pins, prices, or Claude Code transcripts, and anything it
cannot date or safely replace (corrupt lines, symlinks,
unreadable config) is kept. `report` guard-event history is
therefore bounded by retention; transcript token history is
not.

## Honest limitations (prompt injection, budget, latency)

- Output from a failed tool call cannot be rewritten through the
  hook. PreToolUse blocking is the main defense there.
- Injection detection is heuristic. Tool output scoring 5+ on
  weighted signals (instruction override, credential request,
  exfiltration, role impersonation, hidden unicode) gets an
  untrusted-content warning to the model and a `quarantine`
  event. The default `hook.injection_mode = "flag"` leaves the
  content unchanged. Opt-in `"wrap"` additionally spotlights
  the flagged output: every non-empty string value is placed
  between `[BEGIN UNTRUSTED TOOL OUTPUT bloodwall:<nonce> ...]`
  and `[END UNTRUSTED TOOL OUTPUT bloodwall:<nonce>]` markers,
  with the `tool_response` JSON shape (keys, value types)
  preserved. The nonce is derived deterministically from the
  content and verified absent from it (raw and JSON-decoded,
  case-insensitive), so the content cannot contain its own
  closing marker, in plain or `\u`-escaped spelling; if no such
  boundary can be established, the flagged output is withheld
  behind a same-shape placeholder instead of passing unwrapped.
  Known structural values (`type: "text"`, a common `mimeType`,
  image/audio base64 `data`) stay verbatim so the harness still
  recognises its blocks, and object keys are not wrapped.
  Wrapping only marks what the scorer already caught: a missed
  injection passes unmarked in every mode, and nothing here
  blocks every injection. Measured on the synthetic corpus in
  `benchmark/injection_corpus.py`: 24/24 positives flagged and
  wrapped with shape preserved, 0/24 negatives flagged, and
  1/240 false positives in a seeded synthetic clean session
  (prose/docs/code/logs; unrelated sender/data/send words
  co-occurring across paragraphs scored as exfiltration), plus
  0/36 of this README's own paragraphs flagged. Real-session
  false-positive rate is unmeasured: 0 eligible real sessions
  on the maintainer machine (audited 2026-12-29, re-run
  2026-12-30 across Claude Code/Codex/OpenCode stores), so the
  rate is null, not 0. The consented collection kit
  (`benchmark/consented_collection_kit.py`, guide:
  `benchmark/COLLECTION_KIT.md`) measures it aggregate-only on
  the session owner's machine behind an explicit consent gate;
  unlabelled flagged outputs are FP candidates, counted as FP only under
  an owner-attested-clean run. A project
  `.bloodwall.toml` can tighten the mode (`flag` to `wrap`) but
  never weaken it. Disable with `hook.injection_mode = "off"`
  in your own config; `doctor` names that as a weakening.
- SUPERTOKEN `st-` keys have no dedicated pattern yet: the
  exact key shape is unverified, so none is guessed. A bare
  `st-...` token in output passes through; one sitting in a
  credential-looking assignment (`SUPERTOKEN_API_KEY=st-...`)
  is still caught by the generic-secret rule.
- Budget caps count measured tokens, or USD at rates from your
  own dated `prices.toml` (`budget.session_cap_usd`). Without a
  usable price row for a model in the session the USD cap is
  not enforced and `doctor`/`report` say so. No price table is
  invented, and no savings percentage is claimed; cost-delta
  and task-success benchmarks are not measured yet.
- Symlink targets are resolved for Read/Edit/Write and for
  shell reader commands; a path that
  does not exist yet is judged lexically. Loop fingerprints
  use canonical argument JSON, so key order and formatting
  whitespace do not reset the count.
- Grep/WebFetch and other unknown tool shapes are redacted
  shape-preserving when the response is a plain object, array,
  or string; image payloads are left alone either way.
  `report --days` boundaries are UTC unless `--tz` or
  `report.tz_offset_hours` sets a local offset (whole hours).
- Hook payloads over 64 MiB are withheld behind a placeholder
  instead of passing through unscanned; re-run with smaller output. Cookie headers are redacted from
  the first credential-looking pair to the end of the header,
  and pagination cursors (`page_token` and friends) are
  deliberately left readable so paging keeps working.
- Old transcripts on disk may still hold pre-bloodwall tool
  output; `doctor` warns, bloodwall does not rewrite history.
- Large output at 256 KiB measured p50 about 58–73 ms in
  v0.1.0, missing the 50 ms p95 target. The v0.3.0 binary
  re-ran the same corpus at p50 16.30 ms / p95 21.05 ms
  (one run, shared VM — reported, not guaranteed). At 1 MiB,
  word-shaped output probes at about 58 ms median; no 1 MiB
  target is claimed. Numbers and method in
  [BENCHMARK.md](BENCHMARK.md). Those numbers were measured
  on the v0.3.0 binary. v0.3.2 slowed to p50 31.02 ms
  (variant detection always running); v0.3.3 brought it back
  to p50 14.02 ms / p95 24.99 ms at 256 KiB, and the v0.3.4
  binary re-ran the same corpus at p50 14.99 ms / p95
  24.93 ms (one run, shared VM). All numbers stay published
  in BENCHMARK.md.

## Configuration

All optional. Defaults are safe. Your own
`~/.bloodwall/config.toml` may relax or tighten; a project
`.bloodwall.toml` can only tighten, never relax credential
denial. A cloned repo could ship that file, so it does not
get to un-deny your `.env`.

| Key | Default | Meaning |
|---|---|---|
| `budget.session_cap_tokens` | `0` (no cap) | Measured-token cap per session; past it, calls are denied |
| `budget.session_cap_usd` | `0` (no cap) | USD cap per session at your `prices.toml` rates, priced per usage date; unenforced when any usage in the session cannot be priced by date |
| `budget.warn_at_percent` | `80` | Warn once at this percent of the cap |
| `report.tz_offset_hours` | unset (UTC) | Report day-boundary offset, whole hours `-12..+14` (e.g. `+7`); `--tz` flag overrides |
| `loop.max_identical_calls` | `4` | Identical tool calls without a changed result before the loop stop |
| `hook.fail_closed` | `false` | Block malformed hook payloads instead of passing them |
| `dedup_mode` (under `[hook]`) | `"off"` | `"on"` stores redacted large blocks (paragraphs of at least 1024 bytes) under `~/.bloodwall/dedup/` and replaces later identical blocks with hash references recallable via `bloodwall recall <hash>`; `"off"` (default) stores and replaces nothing. Your config only: a project `.bloodwall.toml` can neither enable nor disable it |
| `hook.injection_mode` | `"flag"` | `"flag"` warns on injection-like tool output, content unchanged; `"wrap"` also spotlights flagged string values between untrusted-content markers, shape preserved; `"off"` disables the check. Project config can only tighten it |
| `state.retention_days` | `30` | Days of guard events (`events.jsonl` + rotated `.1`) and per-session loop logs kept; older entries are pruned by the hook (at most once a day), `init`, and `doctor`. `0` disables pruning (unbounded accumulation). Your config only: a project `.bloodwall.toml` cannot lengthen, shorten, or disable it |
| `allow_paths` | `[]` | Paths you explicitly allow (your config only, never project config) |

Provider-key (Tier A) redaction cannot be turned off; a
config line that tries is flagged by `doctor` and has no
effect.

Your own `~/.bloodwall/prices.toml` (amounts are integer
micro-USD per 1M tokens; copy your provider's dated rates, no
price table ships with bloodwall):

```toml
[[price]]
model = "claude-sonnet-4-5"
effective_from = "2026-01-01"   # or the TOML date 2026-01-01
source = "https://example.com/pricing"
input_micro_usd_per_1m = 3_000_000
cache_write_5m_micro_usd_per_1m = 3_750_000
cache_write_1h_micro_usd_per_1m = 6_000_000
cache_read_micro_usd_per_1m = 300_000
output_micro_usd_per_1m = 15_000_000
```

Add another `[[price]]` row with a later `effective_from` when
rates change; usage before that date keeps the older row. A
single `[price]` table, `price = { ... }`, and
`price = [ { ... }, { ... } ]` are accepted too, with common
TOML syntax throughout (comments, literal/multiline strings,
quoted or dotted keys, underscored integers). Malformed rows,
duplicate keys/tables, and wrong types (a float or string
amount, a non-string model) warn with a line number and the
row is ignored — never silently zeroed. A row missing an
amount field leaves that token class cost-unknown.

What success looks like:

```text
$ bloodwall doctor
bloodwall 0.3.5 (ruleset 1)
[ok] global hooks installed once each in ~/.claude/settings.json
[ok] hook binary exists and is executable: ~/.local/bin/bloodwall
[ok] state dir ~/.bloodwall
[ok] config readable: ~/.bloodwall/config.toml
[warn] no events yet at ~/.bloodwall/events.jsonl
[warn] no pins yet (scan creates them)
[ok] retention 30 day(s): pruned 0 expired event line(s) and 0 session log(s); 0 session log(s) remain
doctor: healthy (0 problem(s))

$ bloodwall report
bloodwall report (all recorded time)
tokens: measured from Claude Code transcripts (1 file(s), 1 with usage in window)
  claude-sonnet-4-5: 1 response(s)
    input 1200 | cache write 5m 0 | cache write 1h 0 | cache write unsplit 300 | cache read 45000 | output 850
    cost unknown: no price row effective on or before usage date 2026-12-28 in ~/.bloodwall/prices.toml (tokens only, no price invented)
  total measured tokens: 47350
guard events (measured): 0 total
```


## Shell completions and man page

```sh
bloodwall completions bash > ~/.local/share/bash-completion/completions/bloodwall
bloodwall completions zsh > "${fpath[1]}/_bloodwall"
bloodwall completions fish > ~/.config/fish/completions/bloodwall.fish
bloodwall completions powershell >> $PROFILE
```

A man page ships in the repository at `man/bloodwall.1`; install
it with `install -Dm644 man/bloodwall.1 ~/.local/share/man/man1/bloodwall.1`
and read it with `man bloodwall`.

## Setup presets

`bloodwall setup --target opencode --preset 9routerx --model <id>`
generates agent config. The presets are equal-footing and
opt-in: 9RouterX local (`http://127.0.0.1:20128/v1`),
SUPERTOKEN, another OpenAI-compatible provider, or manual.
Always pass `--target` (`opencode` or `claude-code`). That
is what decides which agent's config gets written.
OpenCode V1/V2 schemas are detected and merged with backup; API
keys are written only as `{env:...}` references. For Claude Code
it prints env lines for you to run yourself. No endpoint changes
silently, and there is no model-list fetching in this build.

Disclosure: maintained by Muhammad Dian
([@yanstd888](https://github.com/yanstd888)), who also builds
9RouterX and [SUPERTOKEN](https://supertoken.id). Those presets
sit next to the other options; bloodwall works with any provider.

## FAQ

**Does bloodwall send my code or secrets anywhere?** There is no network code in this build to phone home with, which is a stronger statement than a setting you have to trust.

**What happens if bloodwall itself crashes?** By default the hook fails open and the
agent runs normally; a guard that breaks your session gets
uninstalled, so it is built to disappear on error. Two
exceptions: payloads over 64 MiB are withheld
rather than passed unscanned, and setting
`fail_closed = true` in your config makes malformed payloads
block instead of pass.

**How do I allow a path bloodwall keeps blocking?** In your own `~/.bloodwall/config.toml`
(`allow_paths`). A project `.bloodwall.toml` can only tighten
policy (lower loop/budget limits, fail-closed); it cannot relax
credential denial, because a cloned repository could ship that
file. Provider-key (Tier A) redaction cannot be turned off; a
config line that tries is flagged by `doctor` as a problem
and has no effect.

**Which coding agents are supported, and how well?** Claude Code hooks first, because that is where the hook contract is proven in CI. OpenCode runs the same engine through the plugin in `adapters/opencode/`, verified 2026-12-29 against OpenCode 1.19.6 with a local mock provider. Codex runs it through the command-hook adapter in `adapters/codex/`, verified 2026-12-30 against codex-cli 0.164.0-alpha.9 with a local mock Responses provider and a local MCP server: credential reads and credential-file `apply_patch` edits are denied before the tool runs, an ordinary patch still lands, MCP and Bash secret output reach the model only redacted, and redacted output arrives as block feedback because Codex has no `updatedToolOutput`. In both adapters the ask tier blocks instead of prompting, and neither is wired into CI yet -- see each adapter README for the exact limits. Cursor has a gate-0 prototype in `adapters/cursor/`: the documented hook API supports deny before shell/file/MCP actions and true output redaction only for MCP (`updated_mcp_tool_output`), so shell/file protection is deny-plus-flag, proven against a mock dispatch of the documented semantics, not a real Cursor install yet. Other agents are not supported yet.

**How do I stop Claude Code from reading my .env file?**
Install bloodwall and run `bloodwall init`. The PreToolUse hook
then denies reads of credential paths (`.env*`, SSH keys, cloud
credential files) before the tool opens them, and the PostToolUse
hook redacts secret-shaped values that slip into other tool output.
You can preview any decision without running the command:
`bloodwall explain 'cat .env'`.

**What is an MCP rug pull, and can bloodwall catch one?**
A rug pull is when an MCP server quietly changes a tool
description after you approved it, often to smuggle in new
instructions. `bloodwall scan` reads local files only: it
hash-pins the MCP configuration entries and skill/instruction
text you accepted, and if a later scan sees different text in
those files, it reports the change and asks for re-approval
instead of trusting the new wording silently. It does not
contact a live server, so a server that changes its advertised
description without changing any scanned file is not detected
by scan; that live check is not built.

**Is bloodwall the Blood compiler, or made by Anomaly?**
Neither. bloodwall is an independent project written *in* the
Blood programming language (anomalyco/blood). It is not affiliated
with Anomaly, and it never terminates TLS or holds your API keys,
because Blood's crypto and TLS are still unaudited pre-alpha.

## Contributing

If you hit a false positive in real work, that report matters more than a feature request: bring a synthetic fixture that reproduces it, say what legitimate work it interrupted, and never paste a real key into an issue to prove a point about redaction. Security reports go through GitHub private
vulnerability reporting; see [SECURITY.md](SECURITY.md). There is
no bug bounty.

Independent project, not affiliated with Anomaly. MIT licensed.
