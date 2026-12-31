#!/usr/bin/env python3
"""Real-session inventory + counterfactual replay (anonymised).

Inventories the local transcript stores of common coding agents and,
for Claude Code, Codex, and OpenCode sessions, replays each recorded
tool output through the real `bloodwall hook` PostToolUse path (flag
mode) to price the counterfactual against no bloodwall.

Store locations honour the agents' own overrides:
$CLAUDE_CONFIG_DIR/projects, $CODEX_HOME/{sessions,
archived_sessions}, and $XDG_DATA_HOME/opencode (OpenCode keeps
storage/{session,message,part}/**/*.json and, in newer builds, an
opencode.db SQLite store; both are read, and when a session id
appears in both the SQLite version wins). Other known stores are
inventoried (counts only) but not replayed: their formats are not
parsed here, and an unparsed store is never silently counted as
replayed.

Privacy contract: the output contains aggregates only -- counts,
byte/char totals, distributions. No transcript content, no file
paths, no session ids, no project names, no timestamps ever leave
this script. Run it on your own machine; publish only the JSON.
For a guided, consent-gated run see
benchmark/consented_collection_kit.py and benchmark/COLLECTION_KIT.md.

Labels, honestly:
- inventory counts are MEASURED (files present on this machine);
- cost delta is an ESTIMATE (chars/4 tokens, fixture prices,
  output tokens assumed unchanged, note re-billing assumed;
  transcripts keep only tool-result text, so the original
  tool_response shape is reconstructed per tool name);
- task success is NOT measured by replay: a transcript cannot show
  what the model would have done with redacted/flagged output.
  Only mechanism proxies (outputs redacted/flagged, sessions
  affected) are reported. Real task success needs repeated
  real-model runs with and without bloodwall (spec 24.5).
- distributions are suppressed below 5 sessions: a per-session
  distribution of 1-4 sessions is not anonymised enough to publish.
- mock/harness transcripts are not real sessions: a transcript
  directory inside this repository is refused, and individual
  files resolving into the repository are excluded and counted.

Usage:
  python3 benchmark/real_session_replay.py [path-to-bloodwall]
      [--transcript-dir DIR] [--out FILE]

--transcript-dir replays owner-supplied transcripts instead of the
default stores (the path is never written to the output): Claude
Code / Codex .jsonl files anywhere under DIR, and/or an OpenCode
store directory (DIR itself, or DIR/opencode, containing storage/
or opencode.db). Default output:
benchmark/results-real-sessions.json. Exit 0 even when no eligible
sessions exist: "0 found" is a result, recorded as a blocker, not
an error and never rounded up.
"""
import glob
import json
import os
import sqlite3
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.path.expanduser("~")
MIN_PUBLISH_SESSIONS = 5
FLAG_MARKER = "prompt-injection attempt"


def _env_dir(name, fallback):
    value = os.environ.get(name)
    return os.path.expanduser(value) if value else fallback


def store_dirs():
    """label -> (store dir, session-file glob), env overrides applied.

    Generic product locations; only the label and aggregate counts
    are ever reported. OpenCode's glob is its storage session
    records; its SQLite store is inventoried separately.
    """
    claude = _env_dir("CLAUDE_CONFIG_DIR", os.path.join(HOME, ".claude"))
    codex = _env_dir("CODEX_HOME", os.path.join(HOME, ".codex"))
    xdg_data = _env_dir("XDG_DATA_HOME",
                        os.path.join(HOME, ".local", "share"))
    return {
        "claude-code": (os.path.join(claude, "projects"), "*/*.jsonl"),
        "codex": (os.path.join(codex, "sessions"), "**/*.jsonl"),
        "codex-archived": (os.path.join(codex, "archived_sessions"),
                           "**/*.jsonl"),
        "opencode": (os.path.join(xdg_data, "opencode"),
                     "storage/session/**/*.json"),
        "continue": (os.path.join(HOME, ".continue", "sessions"),
                     "*.json"),
        "cline": (os.path.join(
            HOME, ".config", "Code", "User", "globalStorage",
            "saoudrizwan.claude-dev", "tasks"), "**/*.json"),
        "roo-code": (os.path.join(
            HOME, ".config", "Code", "User", "globalStorage",
            "rooveterinaryinc.roo-cline", "tasks"), "**/*.json"),
        "gemini-cli": (os.path.join(HOME, ".gemini", "tmp"),
                       "**/*.json"),
        "qwen-code": (os.path.join(HOME, ".qwen", "tmp"), "**/*.json"),
        "cursor": (os.path.join(HOME, ".cursor", "projects"),
                   "**/*.jsonl"),
    }


# Back-compat name: resolved once at import (env of this process).
STORES = store_dirs()
CLASSES = ["input", "cache_write_5m", "cache_write_1h",
           "cache_read", "output"]


def inventory():
    out = {}
    for label, (store, pattern) in store_dirs().items():
        files = sorted(glob.glob(os.path.join(store, pattern),
                                  recursive=True))
        entry = {
            "store_present": os.path.isdir(store),
            "session_files": len(files),
            "bytes": sum(os.path.getsize(f) for f in files
                         if os.path.isfile(f)),
        }
        if label == "claude-code":
            entry["projects"] = len({os.path.dirname(f) for f in files})
        if label == "opencode":
            db = os.path.join(store, "opencode.db")
            entry["sqlite_store_present"] = os.path.isfile(db)
            entry["sqlite_store_bytes"] = (
                os.path.getsize(db) if os.path.isfile(db) else 0)
        out[label] = entry
    return out


def parse_prices(path):
    price = {}
    for line in open(path):
        line = line.strip()
        if "_micro_usd_per_1m" in line and "=" in line:
            key, _, val = line.partition("=")
            price[key.strip().replace("_micro_usd_per_1m", "")] = int(val)
    missing = [c for c in CLASSES if c not in price]
    if missing:
        raise RuntimeError(f"prices fixture missing classes: {missing}")
    return price


def text_of(content):
    """Tool-result text: a string, or text blocks joined. Else None."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = [b["text"] for b in content
                 if isinstance(b, dict) and b.get("type") == "text"
                 and isinstance(b.get("text"), str)]
        if parts:
            return "\n".join(parts)
    return None


def _usage_dict():
    return {k: 0 for k in ("input_tokens",
                            "cache_creation_input_tokens",
                            "cache_read_input_tokens",
                            "output_tokens")}


def parse_session(path):
    """Return (tool_outputs, usage_totals) from one Claude transcript.

    tool_outputs: [(tool_name, text, later_assistant_turns)].
    Only structure and lengths are kept by callers; text is used
    solely as hook input on this machine.
    """
    tool_names = {}
    outputs = []          # [name, text, assistant_turns_seen_at_insert]
    assistant_turns = 0
    usage = _usage_dict()
    usage_seen = False
    usage_ids = set()
    turn_ids = set()
    with open(path, errors="ignore") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(obj, dict):
                continue
            msg = obj.get("message")
            if not isinstance(msg, dict):
                continue
            message_id = msg.get("id")
            if not isinstance(message_id, str):
                message_id = None
            real = msg.get("model") != "<synthetic>"
            if (real and isinstance(msg.get("usage"), dict)
                    and message_id not in usage_ids):
                if message_id:
                    usage_ids.add(message_id)
                usage_seen = True
                for k in usage:
                    v = msg["usage"].get(k)
                    if isinstance(v, int):
                        usage[k] += v
            content = msg.get("content")
            if msg.get("role") == "assistant":
                if real and message_id not in turn_ids:
                    assistant_turns += 1
                    if message_id:
                        turn_ids.add(message_id)
                if isinstance(content, list):
                    for b in content:
                        if (isinstance(b, dict)
                                and b.get("type") == "tool_use"):
                            tool_names[b.get("id")] = b.get("name") or "tool"
            elif msg.get("role") == "user" and isinstance(content, list):
                for b in content:
                    if (isinstance(b, dict)
                            and b.get("type") == "tool_result"):
                        text = text_of(b.get("content"))
                        if text is not None:
                            outputs.append([
                                tool_names.get(b.get("tool_use_id"), "tool"),
                                text, assistant_turns])
    result = [(name, text, assistant_turns - seen)
              for name, text, seen in outputs]
    return result, (usage if usage_seen else None)


def parse_codex_session(path):
    """Return (tool_outputs, usage_totals) from one Codex rollout.

    Codex records response_item lines: function_call /
    custom_tool_call (name + call_id), function_call_output /
    custom_tool_call_output (call_id + output), assistant messages,
    and event_msg token_count with cumulative usage. Output may be
    a string or a list of content blocks. Unknown line shapes are
    skipped, never guessed.

    Later turns count model responses, including tool-only ones: a
    call or assistant message that follows a tool output (or a
    non-assistant message) starts a new response, while consecutive
    calls/messages are one response (parallel calls, or commentary
    plus a call). An output's later count is the number of
    responses after the one that called it -- the requests whose
    input carried the output.
    """
    tool_names = {}
    outputs = []
    model_responses = 0
    in_response = False
    usage = _usage_dict()
    usage_seen = False
    with open(path, errors="ignore") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(obj, dict):
                continue
            payload = obj.get("payload")
            if not isinstance(payload, dict):
                continue
            kind = payload.get("type")
            if obj.get("type") == "event_msg" and kind == "token_count":
                info = payload.get("info")
                total = (info.get("total_token_usage")
                         if isinstance(info, dict) else None)
                if isinstance(total, dict):
                    # Cumulative: keep the latest, do not sum.
                    usage_seen = True

                    def count(key):
                        value = total.get(key)
                        return value if isinstance(value, int) \
                            and not isinstance(value, bool) else 0

                    # Codex input_tokens already includes
                    # cached_input_tokens; store only the non-cached
                    # part as input so cached tokens are not counted
                    # twice in the aggregate.
                    cached = count("cached_input_tokens")
                    usage["input_tokens"] = max(
                        0, count("input_tokens") - cached)
                    usage["cache_read_input_tokens"] = cached
                    usage["output_tokens"] = count("output_tokens")
                continue
            if obj.get("type") != "response_item":
                continue
            if kind in ("function_call", "custom_tool_call"):
                if not in_response:
                    model_responses += 1
                    in_response = True
                tool_names[payload.get("call_id")] = \
                    payload.get("name") or "tool"
            elif kind in ("function_call_output",
                          "custom_tool_call_output"):
                text = text_of(payload.get("output"))
                if text is None and isinstance(payload.get("output"), list):
                    parts = [b.get("text") for b in payload["output"]
                             if isinstance(b, dict)
                             and isinstance(b.get("text"), str)]
                    text = "\n".join(parts) if parts else None
                if text is not None:
                    outputs.append([
                        tool_names.get(payload.get("call_id"), "tool"),
                        text, model_responses])
                # The next call/message answers a request that
                # carries this output: a new model response.
                in_response = False
            elif kind == "message":
                if payload.get("role") == "assistant":
                    if not in_response:
                        model_responses += 1
                        in_response = True
                else:
                    in_response = False
    result = [(name, text, model_responses - seen)
              for name, text, seen in outputs]
    return result, (usage if usage_seen else None)


def _opencode_sessions_map(sessions, messages, parts):
    """Assemble {session_id: (tool_outputs, usage)} from records.

    sessions: iterable of session ids. messages: {id: record} with
    sessionID/role/time/tokens. parts: iterable of part records
    with messageID/type/tool/state. Ids are used only to join
    records on this machine; they never reach the output.
    """
    by_session = {sid: [] for sid in sessions}
    for msg in messages.values():
        if msg.get("sessionID") in by_session:
            by_session[msg["sessionID"]].append(msg)
    result = {}
    for sid in sessions:
        msgs = sorted(
            by_session.get(sid, []),
            key=lambda m: ((m.get("time") or {}).get("created") or 0,
                           str(m.get("id") or "")))
        assistant_ids = [m.get("id") for m in msgs
                         if m.get("role") == "assistant"]
        assistant_index = {mid: i for i, mid in enumerate(assistant_ids)}
        usage = _usage_dict()
        usage_seen = False
        for msg in msgs:
            tokens = msg.get("tokens")
            if msg.get("role") == "assistant" and isinstance(tokens, dict):
                usage_seen = True
                cache = tokens.get("cache") or {}
                for key, value in (
                        ("input_tokens", tokens.get("input")),
                        ("output_tokens", tokens.get("output")),
                        ("cache_read_input_tokens", cache.get("read")),
                        ("cache_creation_input_tokens", cache.get("write"))):
                    if isinstance(value, int):
                        usage[key] += value
        outputs = []
        for part in parts:
            if part.get("type") != "tool":
                continue
            msg = messages.get(part.get("messageID"))
            if not msg or msg.get("sessionID") != sid:
                continue
            state = part.get("state") or {}
            text = state.get("output")
            if not isinstance(text, str):
                continue
            seen = assistant_index.get(msg.get("id"),
                                       len(assistant_ids))
            # Later turns are the assistant messages after the one
            # owning this tool part; the owning message itself is
            # not a later turn (a terminal output counts 0).
            later = max(0, len(assistant_ids) - 1 - seen)
            outputs.append((part.get("tool") or "tool", text, later))
        result[sid] = (outputs, usage if usage_seen else None)
    return result


def _opencode_sessions_from_records(sessions, messages, parts):
    return list(_opencode_sessions_map(sessions, messages,
                                       parts).values())


def _inside_repo(path):
    real = os.path.realpath(path)
    repo = os.path.realpath(REPO)
    try:
        return os.path.commonpath([real, repo]) == repo
    except ValueError:
        # Windows: paths on different drives have no common path,
        # so the path cannot be inside the repository.
        return False


def _load_json_records(pattern):
    """({id: record}, excluded_mock_files) for one record glob.

    Each file is checked after symlink resolution: a record file
    resolving into this repository (mock/harness data reached
    through a symlinked storage directory) is excluded and
    counted, never read.
    """
    records = {}
    excluded = 0
    for path in sorted(glob.glob(pattern, recursive=True)):
        if _inside_repo(path):
            excluded += 1
            continue
        try:
            with open(path, errors="ignore") as fh:
                record = json.load(fh)
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(record, dict) and isinstance(record.get("id"), str):
            records[record["id"]] = record
    return records, excluded


def _opencode_sessions_from_db(db):
    """{session_id: (tool_outputs, usage)} from opencode.db.

    Upstream layout: session(id, ...) with no `data` column, and
    message(id, session_id, ..., data) / part(id, message_id, ...,
    data) with identifiers in columns outside the JSON `data`.
    The older assumed layout (identifiers inside `data`) is also
    accepted; column values, when present, win. An unrecognised
    schema yields no sessions rather than a guess. The database
    is opened read-only via an escaped file URI, so paths
    containing '#' or '?' are not parsed as URI syntax.
    """
    try:
        uri = Path(db).resolve().as_uri() + "?mode=ro"
        conn = sqlite3.connect(uri, uri=True)
        try:
            tables = {row[0] for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
            if not {"session", "message", "part"} <= tables:
                return {}

            for table in ("message", "part"):
                columns = {row[1] for row in conn.execute(
                    f"PRAGMA table_info({table})")}
                if "data" not in columns:
                    return {}

            def rows(table, query):
                records = {}
                cursor = conn.execute(query)
                columns = [d[0] for d in cursor.description]
                for row in cursor:
                    values = dict(zip(columns, row))
                    record = {}
                    data = values.get("data")
                    if isinstance(data, (str, bytes)) and data:
                        try:
                            decoded = json.loads(data)
                        except (TypeError, json.JSONDecodeError):
                            if table != "session":
                                continue
                            decoded = None
                        if isinstance(decoded, dict):
                            record = decoded
                    # Column identifiers are authoritative upstream.
                    if isinstance(values.get("id"), str):
                        record["id"] = values["id"]
                    if isinstance(values.get("session_id"), str):
                        record["sessionID"] = values["session_id"]
                    if isinstance(values.get("message_id"), str):
                        record["messageID"] = values["message_id"]
                    if isinstance(record.get("id"), str):
                        records[record["id"]] = record
                return records

            sessions = rows("session", "SELECT * FROM session")
            messages = rows("message", "SELECT * FROM message")
            parts = list(rows("part", "SELECT * FROM part").values())
        finally:
            conn.close()
    except (sqlite3.Error, OSError, ValueError):
        return {}
    return _opencode_sessions_map(list(sessions), messages, parts)


def _parse_opencode_store(store):
    """(sessions, excluded_mock_files) for one OpenCode store.

    Both stores are read: storage/{session,message,part}/**/*.json
    and opencode.db. When a session id appears in both, the
    SQLite version wins (it is the newer store); sessions present
    in only one are kept. Record files and the database are each
    checked after symlink resolution: anything resolving into
    this repository is excluded and counted, never read.
    """
    excluded = 0
    merged = {}
    storage = os.path.join(store, "storage")
    if os.path.isdir(storage):
        sessions, n = _load_json_records(
            os.path.join(storage, "session", "**", "*.json"))
        excluded += n
        messages, n = _load_json_records(
            os.path.join(storage, "message", "**", "*.json"))
        excluded += n
        parts, n = _load_json_records(
            os.path.join(storage, "part", "**", "*.json"))
        excluded += n
        merged.update(_opencode_sessions_map(
            list(sessions), messages, list(parts.values())))
    db = os.path.join(store, "opencode.db")
    if os.path.isfile(db):
        if _inside_repo(db):
            excluded += 1
        else:
            merged.update(_opencode_sessions_from_db(db))
    return list(merged.values()), excluded


def parse_opencode_store(store):
    """Return [(tool_outputs, usage), ...] for one OpenCode store."""
    sessions, _excluded = _parse_opencode_store(store)
    return sessions


def _sniff_jsonl_format(path):
    """'claude-code', 'codex', or None, from line structure only."""
    try:
        with open(path, errors="ignore") as fh:
            for _ in range(50):
                line = fh.readline()
                if not line:
                    break
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(obj, dict):
                    continue
                if isinstance(obj.get("message"), dict) and \
                        obj["message"].get("role") in ("user", "assistant"):
                    return "claude-code"
                if obj.get("type") in ("response_item", "event_msg",
                                       "session_meta", "turn_context"):
                    return "codex"
    except OSError:
        return None
    return None


def discover_sessions(transcript_dir=None):
    """Return (sessions_by_format, excluded_mock_files).

    sessions_by_format: {format: [(tool_outputs, usage), ...]} for
    claude-code / codex / opencode. With no transcript_dir the
    default stores are used; with one, .jsonl files under it are
    sniffed per file and an OpenCode store is recognised at DIR or
    DIR/opencode. Files resolving into this repository (mock /
    harness transcripts) are excluded and counted.
    """
    by_format = {"claude-code": [], "codex": [], "opencode": []}
    excluded = 0
    if transcript_dir:
        if _inside_repo(transcript_dir):
            raise ValueError(
                "transcript dir inside the repository refused: "
                "mock/harness transcripts are not real sessions")
        files = sorted(glob.glob(
            os.path.join(transcript_dir, "**", "*.jsonl"),
            recursive=True))
        for path in files:
            if _inside_repo(path):
                excluded += 1
                continue
            fmt = _sniff_jsonl_format(path)
            if fmt == "claude-code":
                by_format[fmt].append(parse_session(path))
            elif fmt == "codex":
                by_format[fmt].append(parse_codex_session(path))
        for candidate in (transcript_dir,
                          os.path.join(transcript_dir, "opencode")):
            if os.path.isdir(os.path.join(candidate, "storage")) or \
                    os.path.isfile(os.path.join(candidate,
                                                 "opencode.db")):
                if _inside_repo(candidate):
                    excluded += 1
                else:
                    # Per-file checks inside: a symlinked storage/
                    # or opencode.db resolving into the repository
                    # is excluded and counted there.
                    sessions, n = _parse_opencode_store(candidate)
                    by_format["opencode"].extend(sessions)
                    excluded += n
                break
        return by_format, excluded
    stores = store_dirs()
    for label, parser in (("claude-code", parse_session),
                          ("codex", parse_codex_session),
                          ("codex-archived", parse_codex_session)):
        store, pattern = stores[label]
        fmt = "claude-code" if label == "claude-code" else "codex"
        for path in sorted(glob.glob(os.path.join(store, pattern),
                                     recursive=True)):
            if _inside_repo(path):
                excluded += 1
                continue
            by_format[fmt].append(parser(path))
    # No store-directory pre-check: each resolved record file and
    # the database are checked (and counted) inside, so a symlinked
    # storage/ or opencode.db into the repository cannot slip past
    # a directory check on the store itself.
    sessions, n = _parse_opencode_store(stores["opencode"][0])
    by_format["opencode"].extend(sessions)
    excluded += n
    return by_format, excluded


# Tool-name aliases across agents, mapped to the Claude Code shape
# names payload_for reconstructs. Unknown tools keep their name and
# replay as a bare string, counted as-is.
TOOL_ALIASES = {
    "bash": "Bash", "shell": "Bash", "exec_command": "Bash",
    "read": "Read", "grep": "Grep", "webfetch": "WebFetch",
    "web_fetch": "WebFetch",
}


def canonical_tool(tool):
    if tool in ("Bash", "Read", "Grep", "WebFetch") \
            or tool.startswith("mcp__"):
        return tool
    return TOOL_ALIASES.get(tool.lower(), tool)


def payload_for(tool, text):
    """Reconstruct the tool_response shape the hook saw live.

    Transcripts store only the model-visible text; shapes mirror
    benchmark/cost_delta_replay.py. Unknown tools replay as a bare
    string, which the hook may pass through untouched -- counted
    as-is, never assumed redacted.
    """
    tool = canonical_tool(tool)
    if tool == "Bash":
        return {"stdout": text, "stderr": "", "interrupted": False,
                "isImage": False}
    if tool == "Read":
        return {"type": "text", "file": {"filePath": "/replay",
                "content": text, "numLines": text.count("\n") + 1,
                "startLine": 1,
                "totalLines": text.count("\n") + 1}}
    if tool == "Grep":
        return {"mode": "content", "numFiles": 1, "content": text,
                "numLines": text.count("\n") + 1}
    if tool == "WebFetch":
        return {"url": "https://example.invalid/", "code": 200,
                "result": text}
    if tool.startswith("mcp__"):
        return [{"type": "text", "text": text}]
    return text


def string_chars(value):
    if isinstance(value, str):
        return len(value)
    if isinstance(value, dict):
        return sum(string_chars(v) for v in value.values())
    if isinstance(value, list):
        return sum(string_chars(v) for v in value)
    return 0


def run_hook(binary, home, cwd, tool, response):
    payload = {"hook_event_name": "PostToolUse",
               "tool_name": canonical_tool(tool),
               "session_id": "real-session-replay", "cwd": cwd,
               "tool_input": {}, "tool_response": response}
    env = dict(os.environ, BLOODWALL_HOME=home)
    r = subprocess.run([binary, "hook"], input=json.dumps(payload),
                       capture_output=True, text=True, env=env,
                       timeout=60)
    if r.returncode != 0:
        raise RuntimeError(f"hook rc={r.returncode}")
    if not r.stdout.strip():
        return None
    return json.loads(r.stdout)["hookSpecificOutput"]


def class_tokens(delta_chars, profile, later_turns, divisor=4):
    tokens = delta_chars / divisor
    out = {c: 0.0 for c in CLASSES}
    if later_turns == 0:
        return out
    if profile == "no-cache":
        out["input"] = tokens * later_turns
    else:
        out["cache_write_5m" if profile == "cache-5m"
            else "cache_write_1h"] = tokens
        out["cache_read"] = tokens * (later_turns - 1)
    return out


def price_usd(class_tok, prices):
    return sum(class_tok[c] * prices[c] for c in CLASSES) / 1e12


def distribution(values):
    if not values:
        return None
    s = sorted(values)

    def pct(p):
        return s[min(len(s) - 1, int(p * len(s)))]
    return {"n": len(s), "min": s[0], "p10": pct(0.10),
            "median": statistics.median(s), "p90": pct(0.90),
            "max": s[-1], "mean": statistics.mean(s),
            "sessions_cost_more": sum(1 for v in s if v > 0),
            "sessions_cost_less": sum(1 for v in s if v < 0),
            "sessions_unchanged": sum(1 for v in s if v == 0)}


def replay_sessions(binary, sessions, prices):
    """Replay parsed sessions: [(tool_outputs, usage), ...]."""
    per_session = {p: [] for p in ("no-cache", "cache-5m", "cache-1h")}
    agg = {"sessions": 0, "sessions_with_tool_outputs": 0,
           "tool_outputs": 0, "raw_chars": 0, "updated_chars": 0,
           "note_chars": 0, "outputs_redacted_or_rewritten": 0,
           "outputs_flagged": 0, "sessions_affected": 0,
           "usage_totals_measured": None}
    usage_sum = None
    with tempfile.TemporaryDirectory() as tmp:
        home = os.path.join(tmp, "home")
        os.makedirs(home)
        for outputs, usage in sessions:
            agg["sessions"] += 1
            if usage is not None:
                usage_sum = usage if usage_sum is None else {
                    k: usage_sum[k] + usage[k] for k in usage}
            if not outputs:
                continue
            agg["sessions_with_tool_outputs"] += 1
            affected = False
            delta = {p: 0.0 for p in per_session}
            for tool, text, later in outputs:
                response = payload_for(tool, text)
                out = run_hook(binary, home, tmp, tool, response)
                updated = response
                note = ""
                if out is not None:
                    updated = out.get("updatedToolOutput", response)
                    note = out.get("additionalContext", "") or ""
                raw_chars = string_chars(response)
                upd_chars = string_chars(updated)
                agg["tool_outputs"] += 1
                agg["raw_chars"] += raw_chars
                agg["updated_chars"] += upd_chars
                agg["note_chars"] += len(note)
                if updated != response:
                    agg["outputs_redacted_or_rewritten"] += 1
                    affected = True
                if FLAG_MARKER in note:
                    agg["outputs_flagged"] += 1
                    affected = True
                d_chars = (upd_chars - raw_chars) + len(note)
                for profile in per_session:
                    delta[profile] += price_usd(
                        class_tokens(d_chars, profile, later), prices)
            if affected:
                agg["sessions_affected"] += 1
            for profile in per_session:
                per_session[profile].append(delta[profile])
    agg["usage_totals_measured"] = usage_sum
    publishable = agg["sessions_with_tool_outputs"] >= MIN_PUBLISH_SESSIONS
    agg["distribution_publishable"] = publishable
    agg["cost_delta_usd_per_session_estimate"] = (
        {p: distribution(v) for p, v in per_session.items()}
        if publishable else None)
    if not publishable and agg["sessions_with_tool_outputs"]:
        agg["distribution_suppressed_reason"] = (
            f"fewer than {MIN_PUBLISH_SESSIONS} sessions with tool "
            "outputs; per-session distribution not anonymised enough")
    return agg


def replay(binary, files, prices):
    """Back-compat wrapper: replay Claude-format files by path."""
    return replay_sessions(binary, [parse_session(f) for f in files],
                           prices)


def main(argv):
    binary = os.path.abspath("./bloodwall")
    transcript_dir = None
    out_path = os.path.join(REPO, "benchmark",
                            "results-real-sessions.json")
    args = list(argv[1:])
    while args:
        a = args.pop(0)
        if a == "--transcript-dir":
            if not args:
                print("--transcript-dir needs a value", file=sys.stderr)
                return 2
            transcript_dir = args.pop(0)
        elif a == "--out":
            if not args:
                print("--out needs a value", file=sys.stderr)
                return 2
            out_path = args.pop(0)
        else:
            binary = os.path.abspath(a)
    prices = parse_prices(os.path.join(REPO, "benchmark",
                                       "prices.fixture.toml"))
    inv = inventory()
    try:
        by_format, excluded_mock = discover_sessions(transcript_dir)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    sessions = [s for fmt in ("claude-code", "codex", "opencode")
                for s in by_format[fmt]]
    source = "owner-supplied-dir" if transcript_dir else "default-stores"
    result = {
        "benchmark": "real-session inventory + replay (anonymised)",
        "labels": {
            "inventory": "measured: files present on this machine",
            "cost_delta": "estimate: chars/4 tokens, fixture prices, "
                          "output tokens assumed unchanged",
            "task_success": "not measured by replay; mechanism "
                            "proxies only (see task_success_proxy)",
        },
        "replay_source": source,
        "inventory_by_store": inv,
        "eligible_sessions_by_format": {
            fmt: len(by_format[fmt]) for fmt in by_format},
        "eligible_sessions": len(sessions),
        "eligible_claude_format_sessions": len(by_format["claude-code"]),
        "excluded_mock_files": excluded_mock,
        "prices_source": "benchmark/prices.fixture.toml (illustrative)",
    }
    if sessions:
        agg = replay_sessions(binary, sessions, prices)
        result["replay"] = agg
        result["task_success_proxy"] = {
            "label": "proxy, not task success",
            "outputs_redacted_or_rewritten":
                agg["outputs_redacted_or_rewritten"],
            "outputs_flagged": agg["outputs_flagged"],
            "sessions_affected": agg["sessions_affected"],
            "sessions_with_tool_outputs":
                agg["sessions_with_tool_outputs"],
        }
        result["blocker"] = None
    else:
        total_files = sum(e["session_files"] for e in inv.values())
        result["replay"] = None
        result["task_success_proxy"] = None
        result["blocker"] = (
            "no eligible real sessions on this machine: "
            f"{total_files} session files across "
            f"{len(inv)} known local transcript stores, "
            "0 replayable Claude Code / Codex / OpenCode sessions "
            "(env overrides $CLAUDE_CONFIG_DIR, $CODEX_HOME, "
            "$XDG_DATA_HOME honoured; mock/harness transcripts "
            "excluded). Cost delta and task success on real "
            "sessions remain unmeasured; synthetic Q3 / mock Q4 "
            "numbers must not be quoted as real-session results. "
            "Unblock: run benchmark/consented_collection_kit.py "
            "where consented real sessions exist (see "
            "benchmark/COLLECTION_KIT.md).")
    with open(out_path, "w") as fh:
        json.dump(result, fh, indent=2)
        fh.write("\n")
    print(json.dumps({k: result[k] for k in
                      ("eligible_sessions",
                       "eligible_sessions_by_format", "blocker")},
                     indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
