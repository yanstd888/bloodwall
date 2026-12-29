# bloodwall for OpenCode

A thin OpenCode plugin that forwards tool calls to the same
`bloodwall hook` engine used for Claude Code:

- `tool.execute.before` → PreToolUse. A bloodwall **deny** throws, which
  is how OpenCode blocks a tool call, so credential-file reads are
  refused before the tool opens them.
- `tool.execute.after` → PostToolUse. Secrets in tool output are
  redacted in place before the result returns to the model, with the
  bloodwall warning appended.

## Install

Copy `bloodwall.js` into a plugin directory OpenCode loads:

```sh
# global
mkdir -p ~/.config/opencode/plugin
cp adapters/opencode/bloodwall.js ~/.config/opencode/plugin/

# or per project
mkdir -p .opencode/plugin
cp adapters/opencode/bloodwall.js .opencode/plugin/
```

The plugin runs `bloodwall` from your `PATH`; set `BLOODWALL_BIN` to an
absolute path if it lives elsewhere. Policy, config, and state are the
usual `~/.bloodwall/` ones, shared with the Claude Code hooks.

## Honest limits

- **Ask becomes block.** bloodwall's ask tier (for example a recursive
  delete outside a build directory) has no prompt channel in
  `tool.execute.before`, so the adapter throws instead of asking. That
  is stricter than Claude Code, never looser.
- **One output string.** OpenCode tool output is a single string, so it
  is wrapped as Bash-shaped stdout for redaction; there is no separate
  stderr channel to preserve, and output metadata is left untouched.
- **Fail-open.** If the binary is missing or errors, the adapter lets
  the tool call proceed, matching bloodwall's Claude Code default.
- Tool names are mapped read/bash/edit/write/grep/glob/webfetch/
  websearch/list/patch → their Claude Code equivalents; unknown tools
  pass through under their own name and still get output redaction.

## Verification

Verified 2026-12-29 against OpenCode 1.19.6 with a local mock
OpenAI-compatible provider (no real account or key): a scripted
`read .env` was denied and a scripted bash echo of a synthetic secret
reached the model only as `[bloodwall: redacted stripe-secret-key]`.
Reproduce with:

```sh
node adapters/opencode/test.mjs                       # adapter vs binary
OPENCODE_BIN=/path/to/opencode \
  node adapters/opencode/harness.mjs                  # full runtime proof
```

The harness needs network on first run only, while OpenCode installs
`@ai-sdk/openai-compatible` into its temp project. It is not wired into
CI yet; the Claude Code harness remains the CI-proven contract.

Two traps worth knowing when driving OpenCode from a script:
`opencode run` reads piped stdin to EOF before starting, so stdin left
open looks exactly like a hang -- close it (`< /dev/null`) or use
`opencode serve`. And OpenCode trusts `$PWD` over the process working
directory, so a stale inherited `PWD` silently runs the session (and
its plugins) in the wrong project.
