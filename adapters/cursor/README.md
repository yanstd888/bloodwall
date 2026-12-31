# bloodwall for Cursor (gate-0 prototype)

A thin Cursor command-hook adapter that forwards agent actions to
the same `bloodwall hook` engine used for Claude Code. It is a
**prototype**: built from the official Cursor hooks documentation
(cursor.com/docs/hooks, fetched 2026-12-30) and proven against a
mock dispatch implementing the documented semantics — **not yet
verified against a real Cursor install** (see Verification).

What the documented Cursor hook API supports, and what this adapter
does with it:

| Surface | Deny before it runs | Redact output |
| --- | --- | --- |
| Shell (`beforeShellExecution`) | Yes — `permission: "deny"`; ask tier keeps its prompt (`"ask"` is enforced here) | **No** — no output-replacement field; `postToolUse` can only flag via `additional_context` after the model already saw the result |
| Read/Write/Grep/Delete/Task (`preToolUse`) | Yes — `"deny"`; ask tier becomes deny (`"ask"` is documented as accepted but **not enforced** on `preToolUse`) | **No** — same flag-only limit |
| File reads (`beforeReadFile`, `beforeTabFileRead`) | Yes — credential paths denied, and a file whose *contents* contain a secret is denied outright, since the read cannot be redacted | **No** |
| MCP tools (`preToolUse` + `postToolUse`) | Yes — `"deny"` | **Yes** — `updated_mcp_tool_output` replaces the result the model sees; this is the one true redaction path Cursor documents |

So the protection model differs from Claude Code/OpenCode: for
shell and file tools the **pre-execution deny is the protection**,
and output redaction exists only for MCP. A secret that a shell
command prints anyway (for example `echo $KEY`) reaches the model;
the adapter flags it with a do-not-repeat warning instead of
pretending it was redacted.

## Install

Merge `hooks.json` from this directory into `~/.cursor/hooks.json`
(all projects) or `<project>/.cursor/hooks.json` (that project;
runs only in a trusted workspace), replacing
`/absolute/path/to/bloodwall` with the real path to your checkout:

```json
{
  "version": 1,
  "hooks": {
    "beforeShellExecution": [
      { "command": "node \"/absolute/path/to/bloodwall/adapters/cursor/bloodwall-hook.mjs\"", "timeout": 15 }
    ],
    "preToolUse": [
      {
        "command": "node \"/absolute/path/to/bloodwall/adapters/cursor/bloodwall-hook.mjs\"",
        "timeout": 15,
        "matcher": "^(Read|Write|Grep|Delete|Task|MCP:.*)$"
      }
    ],
    "beforeReadFile": [
      { "command": "node \"/absolute/path/to/bloodwall/adapters/cursor/bloodwall-hook.mjs\"", "timeout": 25 }
    ],
    "beforeTabFileRead": [
      { "command": "node \"/absolute/path/to/bloodwall/adapters/cursor/bloodwall-hook.mjs\"", "timeout": 25 }
    ],
    "postToolUse": [
      { "command": "node \"/absolute/path/to/bloodwall/adapters/cursor/bloodwall-hook.mjs\"", "timeout": 15 }
    ]
  }
}
```

The file-read hooks get a longer timeout (25s) than the rest
(15s): `beforeReadFile`/`beforeTabFileRead` run two sequential
engine calls (path check, then content scan, up to 10s each), and
the outer deadline must cover both plus Node startup — Cursor
fails open on a hook timeout unless `failClosed` is set, which
would let an unscanned secret-bearing read through. If an engine
call for a read does time out, the adapter denies the read itself
rather than passing unscanned contents.

The `preToolUse` matcher deliberately excludes `Shell`:
`beforeShellExecution` already judges shell commands (with a real
ask prompt), and registering both would charge the engine's loop
counter twice per command. If you widen the matcher to include
`Shell`, expect that double-charge and ask-becomes-deny for shell.

The adapter runs `bloodwall` from your `PATH`; set `BLOODWALL_BIN`
to an absolute path if it lives elsewhere. Policy, config, and
state are the usual `~/.bloodwall/` ones, shared with the Claude
Code hooks, including per-project `.bloodwall.toml`.

On allow the adapter returns `{}` — never `permission: "allow"` —
so it cannot override Cursor's own approval prompts.

## How the translation works

- **Tool names**: `Shell`→`Bash`, `Read`/`Write`/`Grep` as-is,
  `MCP:<tool>`→`mcp__<tool>` (the engine's MCP shapes are keyed on
  that prefix), anything else under its own name.
- **Input keys**: the engine keys file policy on `file_path`; a
  bare `{ path: ".env" }` Read is *not* denied by the engine
  (verified against the binary), so the adapter maps
  `path`/`filePath`/`target_file`/`file` onto `file_path`. Cursor
  documents `tool_input` only by example (`{ command,
  working_directory }` for Shell), so other tools' keys are
  handled defensively, not from a capture.
- **`postToolUse` output**: `tool_output` is a JSON-stringified
  result payload. MCP results go to the engine as-is (object) or as
  the bare string shape it redacts; Shell output is wrapped as
  `{ stdout, stderr }` (a bare string under `Bash` is a shape the
  engine leaves alone); Read output as the file-content shape;
  other tools as a bare string.
- **Content-scan session**: `beforeReadFile` scans under a suffixed
  session id so it does not double-charge the loop counter that
  `preToolUse` already charged for the same read.

## Honest limits

- **No shell/file output redaction.** Documented Cursor hooks
  cannot replace non-MCP tool output. Detection flags via
  `additional_context` after the fact. The denies are the wall;
  the flag is a warning label, and the wording says so.
- **Ask becomes deny on `preToolUse`** (Write/Edit-tier actions,
  MCP, Task): the docs say `ask` is not enforced there. Only shell
  keeps a real prompt, via `beforeShellExecution`. Stricter than
  Claude Code, never looser.
- **Secret-bearing files are unreadable, not redacted.** A notes
  file containing one key is denied whole. That is the documented
  API's fault, but expect friction; move the secret out or ask the
  user for the specific value.
- **Engine gaps carry over**: a `Grep` whose path is a credential
  file and a `Delete` of one are not denied by the engine today
  (verified against the binary), so this adapter does not deny
  them either. `postToolUse` still flags secrets in their output.
- **Fail-open by default.** Missing/erroring binary lets the action
  proceed, matching bloodwall's Claude Code default. Exceptions:
  an engine timeout during a file read denies that read (the
  content scan did not finish), and bloodwall's
  `fail_closed = true` exit 2 passes
  through as exit 2 (Cursor blocks), and Cursor itself blocks
  permission hooks that return invalid JSON. Adding
  `"failClosed": true` to each hook in `hooks.json` makes crashes
  and timeouts block too — stronger, but a broken Node install
  then blocks every tool; opt in knowingly.
- **Cloud agents**: per the docs, project hooks run in cloud
  agents, user hooks do not, and HTTP MCP tools there get a
  redacted placeholder `tool_output` that cannot be replaced.
  Untested here.
- **Tab completions**: only `beforeTabFileRead` is hooked (deny
  credential/secret-bearing files). `afterTabFileEdit` is not.

## Verification

Gate-0, 2026-12-30, bloodwall 0.3.4, **mock dispatch only**:

```sh
node adapters/cursor/test.mjs     # adapter vs binary, documented shapes
node adapters/cursor/harness.mjs  # baseline vs protected mock session
```

The harness implements the documented dispatch semantics and runs
four scripted actions in two phases. Baseline (no hooks): the
synthetic secret reaches the mock model. Protected: `cat .env`
denied at `beforeShellExecution`, a secret-bearing file denied at
`beforeReadFile`, an MCP result reaching the model only as
`[bloodwall: redacted stripe-secret-key]`, and a shell echo
flagged-but-visible — asserted as a known limit so it cannot
silently turn into a false redaction claim.

**Blocker for real-runtime proof**: no Cursor binary or account is
available in the development environment, so payload shapes come
from the official docs, not a capture, and matcher/regex semantics,
exact `tool_input` keys per tool, and `updated_mcp_tool_output`
handling are unverified against the real client. Before this
adapter is called supported, run it in a real Cursor install with
a capture-only hook first (the Codex adapter's method), confirm
the shapes, then re-run the four harness actions for real.
