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
PostToolUse a `tool_response`. Bash arrives as
`tool_name: "Bash"` with `tool_input: { "command": ... }` even
though the model-facing tool is `exec_command`, and its
`tool_response` is a plain string. `apply_patch` also sends the
patch as `tool_input.command` and a plain-string success report as
`tool_response`. An MCP tool arrives as
`tool_name: "mcp__<server>__<tool>"` with its own arguments as
`tool_input`, and its `tool_response` is the MCP result object
(`{ content: [{ type: "text", text: ... }] }` in the captured run).

- **String output is wrapped** as `{ stdout, stderr: "" }` for the
  engine and the redacted `updatedToolOutput.stdout` is unwrapped
  into the block reason. MCP tools (`mcp__*`) are the one
  exception: object/array MCP results (`{ content: [...blocks] }`,
  the runtime-captured shape) pass through as-is and the redacted
  blocks are unwrapped into the block reason, and a bare-string MCP
  result (unit-tested, not seen from this Codex build) goes to the
  engine as the bare string, because that is the MCP shape the
  engine redacts — wrapping it as `{ stdout }` under an `mcp__`
  name is a shape the engine deliberately leaves alone, which
  would silently skip redaction.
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

Verified 2026-12-30 against codex-cli 0.164.0-alpha.9 with a
local mock Responses provider (no real account or key) and
bloodwall 0.3.4. The harness scripts five tool calls in two
phases: `cat .env`, an echo of a synthetic secret, an
`apply_patch` deleting `.env`, an `apply_patch` adding an
ordinary `notes.txt`, and a local stdio MCP tool (`demo.leak`)
returning the synthetic secret. With a capture-only hook
(baseline) the secret reached the mock provider in the Bash and
MCP tool outputs, `.env` was deleted, and `notes.txt` was added —
and that phase is the source of the genuine payload shapes above
(10 captured payloads: Bash, `apply_patch`, `mcp__demo__leak`,
Pre and Post). With this adapter (protected) the cat was denied,
the `.env` patch was denied as ask-tier-turned-deny and `.env`
survived, the ordinary patch still landed, and the echo and MCP
outputs reached the mock only as
`[bloodwall: redacted stripe-secret-key]`. PASS is checked on the
tool-output items in the provider requests and on the files left
behind, not on Codex's console output. Reproduce with:

```sh
node adapters/codex/test.mjs      # adapter vs binary, incl. apply_patch/MCP
node adapters/codex/harness.mjs   # full runtime proof, baseline + protected
```

`CODEX_BIN` and `BLOODWALL_BIN` override the binaries. The
harness needs no network: the mock provider is a localhost HTTP
server speaking the Responses API (`wire_api = "responses"`), the
MCP server is a generated stdio script, and everything runs in
temp dirs that are deleted afterwards
(`BW_CODEX_HARNESS_KEEP=1` keeps them, payload capture included).

Two setup details matter. An unknown model slug gets fallback
metadata from Codex and is never offered `apply_patch`, and a
search-capable model defers MCP tools behind `tool_search`; so
the harness clones a direct-tools entry from the installed
binary's own `codex debug models` catalog, renames it to the mock
slug, turns `supports_search_tool` off, and points
`model_catalog_json` at it. Cloning keeps the catalog schema
exact for that build instead of hardcoding fields that drift.

Still not runtime-proven, unit-covered in `test.mjs` only:
redaction of a secret inside an `apply_patch` PostToolUse string
(the genuine success report carries no file content, so the
runtime run proves the patch PreToolUse deny/allow and the clean
PostToolUse pass, not a redacted patch output); MCP result shapes
other than the captured `{ content: [...blocks] }` object
(bare string, bare block array, embedded-resource blocks,
warning-only content); and any MCP PreToolUse deny (the engine
passes MCP calls through pre-tool today). One MCP server with one
tool, one mock model, and no CI wiring yet — the harness is a
local gate, run by hand against the Codex build you have.
