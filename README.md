![bloodwall](assets/banner.png)

# bloodwall

The firewall between your coding agent and the model. Written in
[Blood](https://github.com/anomalyco/blood).

bloodwall is a local, single-binary hook for coding agents. It sits
between tool results and the model: secrets in tool output get
redacted before the model reads them, prompt-injection-shaped
content gets quarantined as untrusted data, runaway tool loops and
session cost get a brake, and MCP servers and skills get scanned
before you install them. No account, no telemetry, no network calls
you did not ask for.

> Status: **MVP steps 1-3 built, v0.1 in progress.** The CLI, the
> PreToolUse guard, the PostToolUse redaction hook, `scan` with
> hash-pins, and `report` work today (see below). `init`, `setup`,
> and `doctor` are not implemented yet and say so when called.
> Star/watch if you want the v0.1 announcement.

## Proven so far (gate 0, 2026-12-28)

- A Blood prototype hook (`proto/`) redacts secrets in
  `tool_response` and returns `updatedToolOutput` in the exact same
  shape for shell, file, and MCP content blocks. Clean or malformed
  payloads fail open: exit 0, no output, agent unaffected.
- Verified against real **Claude Code 2.1.358** with a local mock
  Anthropic Messages server: across those scenarios, the
  `tool_result` the model received was already redacted. Real hook
  payloads were recorded as fixtures.
- Binary size 148,016 bytes. Hook latency p95 2.6–4.1 ms on a
  16.8 KiB payload (200 warm calls, end to end).
- `blood test` 5/5, `blood check` and `blood lint` clean, built
  with Blood 0.0.25.

## What works today (step 1, 2026-12-28)

- `bloodwall hook` redacts secrets from Claude Code PostToolUse
  payloads (shell, file-read, and MCP tool results), returning
  `updatedToolOutput` in the exact shape the harness sent, plus a
  short note telling the model what kind was closed. Clean,
  malformed, or unknown-shape payloads fail open: exit 0, no
  output, agent unaffected.
- Ruleset v1 covers the AI-provider keys (Anthropic, OpenAI,
  OpenRouter, Groq, Google, Hugging Face, xAI, Replicate,
  Fireworks), common dev/infra tokens (GitHub, GitLab, npm, PyPI,
  AWS, Stripe, Slack, SendGrid, Twilio, Telegram, Shopify,
  DigitalOcean, webhook secrets), and structural cases: private-key
  blocks, JWTs, connection-string and basic-auth passwords, bearer
  and API-key headers, high-entropy env assignments, and wallet
  hex keys in context. Publishable keys (`pk_live_...`) and plain
  identifiers (`hf_model_name`) are left alone on purpose.
- Verified against real Claude Code 2.1.358 with a local mock
  Anthropic server: in all three scenarios the tool result reached the
  model already redacted. 16 package tests, `blood check` and
  `blood lint` clean, binary 200,216 bytes, hook latency p95
  2.3-3.2 ms on a 16.7 KiB payload.
- Not yet: SUPERTOKEN `st-` keys (exact key shape unverified, so no
  pattern is guessed), Grep/WebFetch shapes (no recorded real
  fixture yet, so they are not replaced), injection quarantine,
  and the commands below.

## What works today (step 2, 2026-12-28)

- PreToolUse guard: reading a clear credential file (`.env*` except
  `.env.example`, `~/.ssh/`, `~/.aws/credentials`, `*.pem`, `id_*`,
  known token stores) is denied before the tool runs, through both
  the Read tool and obvious shell reads (`cat`, `grep`, `head`, ...).
  Shell commands are tokenized with quotes, pipes, and separators
  respected; a command bloodwall cannot tokenize with confidence
  asks instead of running unseen.
- Destructive commands ask first: recursive delete outside build
  directories (`node_modules`, `target`, `dist`, ... stay allowed),
  `git reset --hard`, `git push --force` (`--force-with-lease` stays
  allowed), recursive `chmod 777`, destructive SQL, and piping a
  download into a shell.
- Runaway-loop brake: the same tool with byte-identical arguments
  more than 4 times in one session (configurable) is denied with
  the reason and the way out. A changed tool result resets the
  count, so polling that actually changes is not punished.
- Token budget guard: set `budget.session_cap_tokens` in
  `~/.bloodwall/config.toml` and bloodwall measures the session
  from the Claude Code transcript (four usage classes, deduplicated
  by message id), warns once at 80%, and denies past your cap. The
  cap is in tokens, not dollars: no price table is invented. No cap
  is set by default.
- Every guard event is one JSON line in `~/.bloodwall/events.jsonl`
  (deny, ask, loop stop, budget warn/stop, redaction, unknown
  shape) with no tool output and no secret values. State lives in
  `~/.bloodwall/`; `BLOODWALL_HOME` overrides it. Per-project
  relaxation lives in `.bloodwall.toml` (`allow_paths`).
- Verified against real Claude Code 2.1.358 with a local mock
  Anthropic server, five scenarios: Bash/Read/MCP redaction,
  `.env` read denied before execution, destructive `rm` asked and
  not executed. 26 package tests, binary 315,072 bytes, hook
  latency p95 about 2.0 ms (PreToolUse) and 2.7 ms (PostToolUse,
  16 KiB payload).
- Known limits: symlinks into credential paths are matched
  lexically, not resolved; loop fingerprints compare the raw
  argument JSON, so reordered keys count as a different call; the
  budget reads the whole transcript each call until incremental
  offsets land with `report`.

## What works today (step 3, 2026-12-28)

- `bloodwall scan [PATH...]` checks MCP configs, `SKILL.md`,
  `AGENTS.md`, and agent settings before you install them: embedded
  secrets (reported by kind and location, values never printed),
  instruction-override text, credential requests, likely
  exfiltration, download-to-shell, hidden zero-width instructions,
  broad permissions, and remote MCP servers with no visible auth.
  Exit 0 clean, 1 findings, 2 usage error; `--json` for machines.
- Hash-pins: a clean MCP server or skill file is pinned on first
  scan (canonical JSON, FNV-1a 128-bit integrity pin, not a
  cryptographic signature). If a pinned description changes later,
  scan reports a high `pin-changed` finding and refuses to update
  the pin silently; `scan --accept-pins` is the explicit approval.
  Items with high findings are never pinned.
- `bloodwall report [--days N] [--json]` aggregates measured tokens
  per model and class (input, cache write 5m/1h/unsplit, cache
  read, output) from Claude Code transcripts, deduplicated by
  message id, plus guard-event counts from `events.jsonl`. Cost is
  computed only from a dated price table you supply in
  `~/.bloodwall/prices.toml`, in integer micro-USD; without a price
  row the report shows tokens and says cost is unknown. Nothing is
  estimated silently, and `--compare` refuses to invent a
  SUPERTOKEN comparison number without dated package terms.
- 34 package tests, binary 514,672 bytes. Day boundaries in
  `report --days` are UTC for now and labeled as such.

## What v0.1 will add

```text
bloodwall init     install the Claude Code hook + config
bloodwall setup    generate agent config (9RouterX local, SUPERTOKEN,
                   other provider, or manual — equal footing, opt-in)
bloodwall doctor   verify installation, hook, versions
```

Design rules that will not change:

- **Hook, not proxy.** Blood is pre-alpha and its TLS/crypto are
  unaudited, so bloodwall never terminates TLS and never holds your
  API keys. Gateway routing belongs to a local gateway such as
  [9RouterX](https://github.com/yanstd888/9routerx); bloodwall
  guards what the model reads and what may run next.
- **Honest limits.** PostToolUse only runs after a successful tool
  call, so output from failed commands cannot be rewritten through
  the hook; PreToolUse blocking of credential reads is the primary
  defense there. Injection detection is heuristic. Neither limit is
  hidden in fine print.
- **Honest numbers.** Cost reporting separates cached and uncached
  token classes, labels measured vs estimated figures, and never
  claims savings without the token class they came from.
- **Local only.** Core paths declare `needs {}` in Blood — no
  network capability to audit around. Secrets are never written to
  logs, reports, or the recall store.

## Try step 1

Requires Blood 0.0.25 and Clang 16+.

```sh
blood test
blood build -o bloodwall
./bloodwall version
echo '{"hook_event_name":"PostToolUse","tool_name":"Bash","tool_response":{"stdout":"KEY=sk_live_example","stderr":"","interrupted":false,"isImage":false,"noOutputExpected":false}}' | ./bloodwall hook
```

The gate-0 prototype that proved the hook mechanism lives in
`proto/` as an archive.

## Disclosure

Maintained by Muhammad Dian ([@yanstd888](https://github.com/yanstd888)),
who also builds 9RouterX and [SUPERTOKEN](https://supertoken.id).
Setup presets for those are opt-in and sit next to other-provider
and manual options; bloodwall works with any provider and never
reroutes traffic silently.

Independent project, not affiliated with Anomaly. MIT licensed.
