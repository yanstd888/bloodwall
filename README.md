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

> Status: **prototype proven, v0.1 in progress.** The hook mechanism
> is verified end to end (see below); the full command surface is
> not released yet. Star/watch if you want the v0.1 announcement.

## Proven so far (gate 0, 2026-12-28)

- A Blood prototype hook (`proto/`) redacts secrets in
  `tool_response` and returns `updatedToolOutput` in the exact same
  shape for Bash, Read, and MCP content blocks. Clean or malformed
  payloads fail open: exit 0, no output, agent unaffected.
- Verified against real **Claude Code 2.1.358** with a local mock
  Anthropic Messages server: in Bash, Read, and MCP scenarios, the
  `tool_result` the model received was already redacted. Real hook
  payloads were recorded as fixtures.
- Binary size 148,016 bytes. Hook latency p95 2.6–4.1 ms on a
  16.8 KiB payload (200 warm calls, end to end).
- `blood test` 5/5, `blood check` and `blood lint` clean, built
  with Blood 0.0.25.

## What v0.1 will add

```text
bloodwall init     install the Claude Code hook + config
bloodwall scan     check MCP configs / SKILL.md / AGENTS.md, hash-pin tools
bloodwall report   session cost by token class, leaks closed, loops stopped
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

## Try the prototype

Requires Blood 0.0.25 and Clang 16+.

```sh
cd proto
blood test
blood build
echo '{"tool_name":"Bash","tool_response":{"stdout":"KEY=sk_live_example1234567890","stderr":"","interrupted":false,"isImage":false,"noOutputExpected":false}}' | ./bloodwall-gate0
```

## Disclosure

Maintained by Muhammad Dian ([@yanstd888](https://github.com/yanstd888)),
who also builds 9RouterX and [SUPERTOKEN](https://supertoken.id).
Setup presets for those are opt-in and sit next to other-provider
and manual options; bloodwall works with any provider and never
reroutes traffic silently.

Independent project, not affiliated with Anomaly. MIT licensed.
