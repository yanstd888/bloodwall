# bloodwall for Codex

A thin Codex command-hook adapter that forwards tool calls to the
same `bloodwall hook` engine used for Claude Code:

- `PreToolUse` → bloodwall policy. A **deny** (for example
  `cat .env`) is returned as `permissionDecision: "deny"`, which
  Codex honors, so the tool never runs.
- `PostToolUse` → bloodwall redaction. Codex has no
  `updatedToolOutput`, so a redacted result is returned as
  `{ "decision": "block", "reason": "<redacted text>" }`. The model
  reads the reason as the tool feedback: it sees exactly the
  redacted text, never the original.

## Install

Merge `hooks.json` from this directory into `~/.codex/hooks.json`,
replacing `/absolute/path/to/bloodwall` with the real path to your
checkout (or wherever you copied `bloodwall-hook.mjs`):

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash|apply_patch|mcp__.*",
        "hooks": [
          {
            "type": "command",
            "command": "node \"/absolute/path/to/bloodwall/adapters/codex/bloodwall-hook.mjs\"",
            "timeout": 15
          }
        ]
      }
    ],
    "PostToolUse": [
      {
        "matcher": "Bash|apply_patch|mcp__.*",
        "hooks": [
          {
            "type": "command",
            "command": "node \"/absolute/path/to/bloodwall/adapters/codex/bloodwall-hook.mjs\"",
            "timeout": 15
          }
        ]
      }
    ]
  }
}
```

Codex asks you to review and trust new hooks before they run; that
review is the real install gate. (`codex exec
--dangerously-bypass-hook-trust` skips it for one invocation and is
meant for automation that already vetted the hook source, like the
harness below — not for daily use.)

Use the bloodwall binary built from the same release as this adapter.
The adapter runs `bloodwall` from your `PATH`; set `BLOODWALL_BIN`
to an absolute path if it lives elsewhere. Policy, config, and
state are the usual `~/.bloodwall/` ones, shared with the Claude
Code hooks, including per-project `.bloodwall.toml`.

## How the translation works

Codex payloads (captured from a real run by the harness) carry
`session_id`, `turn_id`, `cwd`, `hook_event_name`, `model`,
`permission_mode`, `tool_name`, `tool_input`, `tool_use_id`, and on
PostToolUse a plain-string `tool_response`. Bash arrives as
`tool_name: "Bash"` with `tool_input: { "command": ... }` even
though the model-facing tool is `exec_command`.

- **String output is wrapped** as `{ stdout, stderr: "" }` for the
  engine and the redacted `updatedToolOutput.stdout` is unwrapped
  into the block reason. MCP tools (`mcp__*`) are the one
  exception: their string output goes to the engine as the bare
  string, because that is the MCP shape the engine redacts —
  wrapping it as `{ stdout }` under an `mcp__` name is a shape the
  engine deliberately leaves alone, which would silently skip
  redaction. Object/array MCP results (`{ content: [...blocks] }`)
  pass through as-is and the redacted blocks are unwrapped into
  the block reason.
- **`apply_patch`** sends the original patch as `tool_input.command`.
  The engine checks each target path (`*** Add/Update/Delete File:`,
  `*** Move to:`) against the credential policy and uses the whole
  patch for loop tracking.
- **Warning-only results** (injection flag mode: nothing redacted,
  but the output looks like an instruction override) block the
  same way, with the unchanged text plus the bloodwall warning
  appended, so the warning still reaches the model.

## Honest limits

- **Ask becomes deny.** bloodwall's ask tier (for example a
  recursive delete outside a build directory, or editing a
  credential file) has no prompt decision in Codex hooks, so the
  adapter blocks it and says why in the reason. That is stricter
  than Claude Code, never looser; run the command yourself if it
  is intended.
- **Redaction looks like a block.** Because the redacted text
  rides in a `decision: "block"` reason, Codex presents the tool
  result as blocked feedback rather than a normal result. The
  model still gets the full redacted output; expect it to
  occasionally comment on the "block".
- **One output string.** Codex tool output is a single string
  (command output with its header already merged in), so there is
  no separate stderr channel to preserve.
- **Fail-open.** If the binary is missing or errors, the adapter
  lets the tool call proceed, matching bloodwall's Claude Code
  default. The exception is `fail_closed = true`: bloodwall's
  exit 2 is passed through as exit 2 with bloodwall's stderr,
  and its deny/withheld verdict on a malformed or unknown-event
  payload is translated into a deny/block instead of passing
  the call or its output through unchecked.
- The matcher covers `Bash`, `apply_patch`, and `mcp__*`. Other
  Codex tools are not hooked; widen the matcher in your
  `hooks.json` if you want unknown tools redacted too (the
  adapter passes them through the engine under their own name).

## Verification

Verified 2026-12-29 against codex-cli 0.164.0-alpha.9 with a
local mock Responses provider (no real account or key) and
bloodwall 0.3.3. The harness scripts `cat .env` and an echo of a
synthetic secret in two phases: with a capture-only hook the
secret reached the mock provider in the tool outputs (baseline
leak, and the source of the genuine payload shapes above); with
this adapter the cat was denied and the echo reached the mock
only as `[bloodwall: redacted stripe-secret-key]`. Reproduce
with:

```sh
node adapters/codex/test.mjs      # adapter vs binary, incl. apply_patch/MCP
node adapters/codex/harness.mjs   # full runtime proof, baseline + protected
```

`CODEX_BIN` and `BLOODWALL_BIN` override the binaries. The
harness needs no network: the mock provider is a localhost HTTP
server speaking the Responses API (`wire_api = "responses"`), and
everything runs in temp dirs that are deleted afterwards
(`BW_CODEX_HARNESS_KEEP=1` keeps them, payload capture included).

Not runtime-proven yet: `apply_patch` and MCP tool calls. The
Codex build above did not offer `apply_patch` to the mock model,
and no MCP server was wired into the harness, so those two paths
are covered by `test.mjs` against the documented payload shapes
only. The Bash deny/redact path is the runtime-proven contract.
