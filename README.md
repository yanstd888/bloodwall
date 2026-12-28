![bloodwall](assets/banner.png)

**English** | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md) | [简体中文](README.zh-CN.md) | [Português](README.pt-BR.md) | [日本語](README.ja.md)

# bloodwall

[![Release](https://img.shields.io/github/v/release/yanstd888/bloodwall)](https://github.com/yanstd888/bloodwall/releases) [![License: MIT](https://img.shields.io/badge/license-MIT-red.svg)](LICENSE) [![CI](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml) [![Harness](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml)

Website: [yanstd.dev/bloodwall](https://yanstd.dev/bloodwall/)

**bloodwall is an agent security firewall for Claude Code hooks** —
the firewall between your coding agent and the model. Written in
the [Blood programming language](https://github.com/anomalyco/blood),
it combines secret redaction, a credential guard, MCP security
scanning, and a token cost guard in one local binary.

bloodwall is a local, single-binary hook for coding agents. Secrets
in tool output are redacted before the model reads them, credential
files are denied before a tool opens them, runaway loops and
session token spend get a brake, and MCP servers and skills are
scanned and hash-pinned before you install them. No account, no
telemetry, and this build makes no network calls at all.

**Claude Code only today.** The hook contract is proven there;
OpenCode gets config generation, and other agents are not
supported yet (see FAQ).

> Status: **v0.3.2.** Injection flagging, shell completions
> and a man page, report timezone and USD budget cap, and a
> full external review hardening pass, on top of v0.3.1.
> `bloodwall version` reports `0.3.2`.
> Building from source needs Blood 0.0.26 and Clang 16+.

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
pinned-version form is `sh install.sh v0.3.2`. To upgrade,
re-run the installer; it replaces the binary in place and
leaves your hooks and config alone. Add `--init`
if you also want it to merge the hooks and run `doctor`.

```sh
curl -fsSL https://raw.githubusercontent.com/yanstd888/bloodwall/main/install.sh | sh
bloodwall init    # merges hooks into Claude Code settings, with backup
bloodwall doctor  # read-only check that everything is wired up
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
gh attestation verify bloodwall-v0.3.2-linux-x86_64 --repo yanstd888/bloodwall
```

Then move it onto your `PATH` under the plain name
`bloodwall` (so `init` records that stable name in your hook
settings, not the versioned download filename), then install
the hook.

Linux:

```sh
grep 'bloodwall-v0.3.2-linux-x86_64$' SHA256SUMS.txt | sha256sum -c -
chmod +x bloodwall-v0.3.2-linux-x86_64
mkdir -p ~/.local/bin
mv bloodwall-v0.3.2-linux-x86_64 ~/.local/bin/bloodwall
bloodwall init    # merges hooks into Claude Code settings, with backup
bloodwall doctor  # read-only check that everything is wired up
```

macOS (same flow, `shasum` instead of `sha256sum`):

```sh
grep 'bloodwall-v0.3.2-macos-arm64$' SHA256SUMS.txt | shasum -a 256 -c -
chmod +x bloodwall-v0.3.2-macos-arm64
mkdir -p ~/.local/bin
mv bloodwall-v0.3.2-macos-arm64 ~/.local/bin/bloodwall
bloodwall init && bloodwall doctor
```

Windows (PowerShell; compare the printed hash with the
`bloodwall-v0.3.2-windows-x86_64.exe` line in `SHA256SUMS.txt`,
then rename the file to `bloodwall.exe` in a folder on your
`PATH`):

```powershell
(Get-FileHash .\bloodwall-v0.3.2-windows-x86_64.exe -Algorithm SHA256).Hash
Move-Item .\bloodwall-v0.3.2-windows-x86_64.exe $env:USERPROFILE\bin\bloodwall.exe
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
unseen. The same tool with identical arguments more than 4 times
without a changed result is stopped as a loop. An optional budget
cap in measured tokens, or in USD at rates from your own dated
`prices.toml`, warns at 80% and denies past your cap; no cap is
set by default. A USD cap is enforced only when every model in
the session has a usable price row — otherwise it is reported
as not enforced, never priced by guesswork.

**Scan and report.** `bloodwall scan` checks MCP configs,
`SKILL.md`, `AGENTS.md`, and agent settings before install:
embedded secrets (kind and location, never the value),
instruction-override text, credential requests, likely
exfiltration, download-to-shell, hidden zero-width instructions,
broad permissions, remote MCP without visible auth. Clean items
are hash-pinned; a changed description later is a high
`pin-changed` finding, and `--accept-pins` is the only way to
approve it. Retargeting a pinned symlink counts too.
`bloodwall report` aggregates measured tokens per
model and cache class from Claude Code transcripts plus
guard-event counts. Cost appears only from a dated price table
you supply; otherwise the report shows tokens and says so.
Day boundaries are UTC by default; `report --tz +7` (or
`report.tz_offset_hours = +7` in config) moves them to your
local day, labeled in the output.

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
secrets, `pins.json`); `BLOODWALL_HOME` overrides it.

## Honest limitations (prompt injection, budget, latency)

- Output from a failed tool call cannot be rewritten through the
  hook. PreToolUse blocking is the main defense there.
- Injection detection is heuristic and flag-only: tool output
  scoring 5+ on weighted signals (instruction override,
  credential request, exfiltration, role impersonation,
  hidden unicode) gets an untrusted-content warning to the
  model and a `quarantine` event. The content itself is not
  wrapped or removed yet, and nothing here blocks every
  injection. Disable with `hook.injection_mode = "off"`.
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
  on the v0.3.0 binary. The v0.3.2 binary re-ran the same
  corpus at p50 31.02 ms / p95 34.08 ms at 256 KiB — slower,
  because variant detection now always runs; both numbers
  stay published in BENCHMARK.md.

## Configuration

All optional. Defaults are safe. Your own
`~/.bloodwall/config.toml` may relax or tighten; a project
`.bloodwall.toml` can only tighten, never relax credential
denial. A cloned repo could ship that file, so it does not
get to un-deny your `.env`.

| Key | Default | Meaning |
|---|---|---|
| `budget.session_cap_tokens` | `0` (no cap) | Measured-token cap per session; past it, calls are denied |
| `budget.session_cap_usd` | `0` (no cap) | USD cap per session at your `prices.toml` rates; unenforced without a usable price row for every model in the session |
| `budget.warn_at_percent` | `80` | Warn once at this percent of the cap |
| `report.tz_offset_hours` | unset (UTC) | Report day-boundary offset, whole hours `-12..+14` (e.g. `+7`); `--tz` flag overrides |
| `loop.max_identical_calls` | `4` | Identical tool calls without a changed result before the loop stop |
| `hook.fail_closed` | `false` | Block malformed hook payloads instead of passing them |
| `hook.injection_mode` | `"flag"` | `"flag"` warns on injection-like tool output; `"off"` disables the check |
| `allow_paths` | `[]` | Paths you explicitly allow (your config only, never project config) |

Provider-key (Tier A) redaction cannot be turned off; a
config line that tries is flagged by `doctor` and has no
effect.

What success looks like:

```text
$ bloodwall doctor
bloodwall 0.3.2 (ruleset 1)
[ok] global hooks installed once each in ~/.claude/settings.json
[ok] hook binary exists and is executable: ~/.local/bin/bloodwall
[ok] state dir ~/.bloodwall
[ok] config readable: ~/.bloodwall/config.toml
[warn] no events yet at ~/.bloodwall/events.jsonl
[warn] no pins yet (scan creates them)
doctor: healthy (0 problem(s))

$ bloodwall report
bloodwall report (all recorded time)
tokens: measured from Claude Code transcripts (1 file(s), 1 with usage in window)
  claude-sonnet-4-5: 1 response(s)
    input 1200 | cache write 5m 0 | cache write 1h 0 | cache write unsplit 300 | cache read 45000 | output 850
    cost unknown: no dated price row for this model in ~/.bloodwall/prices.toml (tokens only, no price invented)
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

**Network behaviour.** There is no network code in this build to phone home with, which is a stronger statement than a setting you have to trust.

**Crash behaviour.** By default the hook fails open and the
agent runs normally; a guard that breaks your session gets
uninstalled, so it is built to disappear on error. Two
exceptions: payloads over 64 MiB are withheld
rather than passed unscanned, and setting
`fail_closed = true` in your config makes malformed payloads
block instead of pass.

**Relaxing a path.** In your own `~/.bloodwall/config.toml`
(`allow_paths`). A project `.bloodwall.toml` can only tighten
policy (lower loop/budget limits, fail-closed); it cannot relax
credential denial, because a cloned repository could ship that
file. Provider-key (Tier A) redaction cannot be turned off; a
config line that tries is flagged by `doctor` as a problem
and has no effect.

**Supported agents.** Claude Code hooks first, because that is where the hook contract is proven; OpenCode gets config generation today, and wiring its hook surface waits until it can be verified the same way rather than promised from a spec sheet.

## Contributing

If you hit a false positive in real work, that report matters more than a feature request: bring a synthetic fixture that reproduces it, say what legitimate work it interrupted, and never paste a real key into an issue to prove a point about redaction. Security reports go through GitHub private
vulnerability reporting; see [SECURITY.md](SECURITY.md). There is
no bug bounty.

Independent project, not affiliated with Anomaly. MIT licensed.
