#!/usr/bin/env python3
"""Regression tests for real_session_replay parsers/discovery.

Synthetic Codex rollouts and OpenCode stores (JSON records and
SQLite, including the upstream schema) built in a temp directory.
Covers: Codex cached-input accounting, tool-only model responses
in later-turn counts (sequential vs parallel calls), OpenCode
owning-message exclusion, reading both OpenCode stores with the
SQLite version winning duplicate session ids, escaped SQLite
file URIs, the upstream OpenCode schema, Windows different-drive
paths, and symlink-into-repository exclusion for OpenCode record
files and opencode.db in both discovery modes.

Run: python3 benchmark/test_real_session_replay.py
"""
import json
import os
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import real_session_replay as replay  # noqa: E402


def codex_session(path, events, usage=None):
    lines = [{"type": "session_meta", "payload": {"id": "ses-1"}}]
    for kind, extra in events:
        payload = {"type": kind}
        payload.update(extra)
        lines.append({"type": "response_item", "payload": payload})
    if usage:
        lines.append({"type": "event_msg", "payload": {
            "type": "token_count",
            "info": {"total_token_usage": usage}}})
    with open(path, "w") as fh:
        for line in lines:
            fh.write(json.dumps(line) + "\n")


def call(call_id):
    return ("function_call", {"name": "shell", "call_id": call_id})


def result(call_id, text):
    return ("function_call_output",
            {"call_id": call_id, "output": text})


def assistant():
    return ("message", {"role": "assistant", "content": []})


def opencode_json_store(root, sid, outputs, msg_id="msg-1"):
    records = {
        "session": [{"id": sid}],
        "message": [{"id": msg_id, "sessionID": sid,
                     "role": "assistant", "time": {"created": 1},
                     "tokens": {"input": 10, "output": 5,
                                "cache": {"read": 2, "write": 1}}}],
        "part": [{"id": f"prt-{i}", "messageID": msg_id,
                  "type": "tool", "tool": "bash",
                  "state": {"status": "completed", "output": text}}
                 for i, text in enumerate(outputs)],
    }
    for kind, recs in records.items():
        directory = os.path.join(root, "storage", kind)
        os.makedirs(directory, exist_ok=True)
        for record in recs:
            with open(os.path.join(directory, record["id"] + ".json"),
                      "w") as fh:
                json.dump(record, fh)


def opencode_db_legacy(root, sid, output, msg_id="msg-db"):
    """Assumed layout: identifiers inside the JSON `data` column."""
    conn = sqlite3.connect(os.path.join(root, "opencode.db"))
    for table, records in (
            ("session", [{"id": sid}]),
            ("message", [{"id": msg_id, "sessionID": sid,
                          "role": "assistant",
                          "time": {"created": 1}}]),
            ("part", [{"id": "prt-db", "messageID": msg_id,
                       "type": "tool", "tool": "bash",
                       "state": {"status": "completed",
                                 "output": output}}])):
        conn.execute(f"CREATE TABLE {table} (id TEXT, data TEXT)")
        for record in records:
            conn.execute(f"INSERT INTO {table} VALUES (?, ?)",
                         (record["id"], json.dumps(record)))
    conn.commit()
    conn.close()


def opencode_db_upstream(root, sid, output):
    """Upstream layout: no session.data; ids in columns."""
    conn = sqlite3.connect(os.path.join(root, "opencode.db"))
    conn.execute("CREATE TABLE session (id TEXT PRIMARY KEY, "
                 "project_id TEXT, time_created INTEGER)")
    conn.execute("CREATE TABLE message (id TEXT PRIMARY KEY, "
                 "session_id TEXT, time_created INTEGER, data TEXT)")
    conn.execute("CREATE TABLE part (id TEXT PRIMARY KEY, "
                 "message_id TEXT, session_id TEXT, data TEXT)")
    conn.execute("INSERT INTO session VALUES (?, 'proj', 1)", (sid,))
    conn.execute(
        "INSERT INTO message VALUES ('msg-up', ?, 1, ?)",
        (sid, json.dumps({"role": "assistant",
                          "time": {"created": 1},
                          "tokens": {"input": 7, "output": 3,
                                     "cache": {"read": 1,
                                               "write": 0}}})))
    conn.execute(
        "INSERT INTO part VALUES ('prt-up', 'msg-up', ?, ?)",
        (sid, json.dumps({"type": "tool", "tool": "bash",
                          "state": {"status": "completed",
                                    "output": output}})))
    conn.commit()
    conn.close()


class CodexParserTest(unittest.TestCase):
    def parse(self, tmp, events, usage=None):
        path = os.path.join(tmp, "rollout.jsonl")
        codex_session(path, events, usage)
        return replay.parse_codex_session(path)

    def test_cached_input_not_counted_twice(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, usage = self.parse(
                tmp, [call("a"), result("a", "x"), assistant()],
                usage={"input_tokens": 1000,
                       "cached_input_tokens": 800,
                       "output_tokens": 50})
            self.assertEqual(usage["input_tokens"], 200)
            self.assertEqual(usage["cache_read_input_tokens"], 800)
            self.assertEqual(usage["output_tokens"], 50)

    def test_tool_only_responses_count_as_later_turns(self):
        with tempfile.TemporaryDirectory() as tmp:
            outputs, _ = self.parse(tmp, [
                call("a"), result("a", "A"),
                call("b"), result("b", "B"),
                assistant()])
            self.assertEqual([o[2] for o in outputs], [2, 1])

    def test_parallel_calls_are_one_response(self):
        with tempfile.TemporaryDirectory() as tmp:
            outputs, _ = self.parse(tmp, [
                call("a"), call("b"),
                result("a", "A"), result("b", "B"),
                assistant()])
            self.assertEqual([o[2] for o in outputs], [1, 1])

    def test_commentary_plus_call_is_one_response(self):
        with tempfile.TemporaryDirectory() as tmp:
            outputs, _ = self.parse(tmp, [
                assistant(), call("a"), result("a", "A"),
                assistant()])
            self.assertEqual([o[2] for o in outputs], [1])

    def test_terminal_output_has_no_later_turns(self):
        with tempfile.TemporaryDirectory() as tmp:
            outputs, _ = self.parse(
                tmp, [call("a"), result("a", "A")])
            self.assertEqual([o[2] for o in outputs], [0])


class OpenCodeStoreTest(unittest.TestCase):
    def test_owning_message_excluded_from_later_turns(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = os.path.join(tmp, "opencode")
            os.makedirs(store)
            opencode_json_store(store, "ses-1", ["only"])
            sessions = replay.parse_opencode_store(store)
            self.assertEqual(sessions[0][0][0][2], 0)

    def test_both_stores_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = os.path.join(tmp, "opencode")
            os.makedirs(store)
            opencode_json_store(store, "ses-json", ["from-json"])
            opencode_db_legacy(store, "ses-db", "from-db")
            sessions = replay.parse_opencode_store(store)
            texts = sorted(o[1] for s in sessions for o in s[0])
            self.assertEqual(texts, ["from-db", "from-json"])

    def test_sqlite_wins_duplicate_session_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = os.path.join(tmp, "opencode")
            os.makedirs(store)
            opencode_json_store(store, "ses-dup", ["from-json"])
            opencode_db_legacy(store, "ses-dup", "from-db")
            sessions = replay.parse_opencode_store(store)
            self.assertEqual(len(sessions), 1)
            self.assertEqual(sessions[0][0][0][1], "from-db")

    def test_upstream_sqlite_schema(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = os.path.join(tmp, "opencode")
            os.makedirs(store)
            opencode_db_upstream(store, "ses-up", "upstream-out")
            sessions = replay.parse_opencode_store(store)
            self.assertEqual(len(sessions), 1)
            self.assertEqual(sessions[0][0][0][1], "upstream-out")
            self.assertEqual(sessions[0][0][0][2], 0)
            self.assertEqual(sessions[0][1]["input_tokens"], 7)
            self.assertEqual(
                sessions[0][1]["cache_read_input_tokens"], 1)

    def test_db_path_with_uri_characters(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = os.path.join(tmp, "C#?x", "opencode")
            os.makedirs(store)
            opencode_db_legacy(store, "ses-uri", "uri-out")
            sessions = replay.parse_opencode_store(store)
            self.assertEqual(len(sessions), 1)
            self.assertEqual(sessions[0][0][0][1], "uri-out")


class InsideRepoTest(unittest.TestCase):
    def test_different_windows_drive_is_outside(self):
        # ntpath.commonpath raises ValueError across drives; the
        # check must answer False instead of propagating.
        with mock.patch.object(replay.os.path, "commonpath",
                               side_effect=ValueError("drives")):
            self.assertFalse(replay._inside_repo("/anywhere"))


class SymlinkExclusionTest(unittest.TestCase):
    """Resolved OpenCode files inside the repo are excluded+counted."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        tmp = self.tmp.name
        self.fake_repo = os.path.join(tmp, "fakerepo")
        os.makedirs(self.fake_repo)
        opencode_json_store(self.fake_repo, "ses-mock", ["mock-out"])
        opencode_db_legacy(self.fake_repo, "ses-mockdb", "mock-db")
        patcher = mock.patch.object(
            replay, "REPO", os.path.realpath(self.fake_repo))
        patcher.start()
        self.addCleanup(patcher.stop)

    def external_store(self, name, link_name, target):
        store = os.path.join(self.tmp.name, name)
        os.makedirs(store)
        os.symlink(target, os.path.join(store, link_name))
        return store

    def test_symlinked_storage_excluded_and_counted(self):
        store = self.external_store(
            "ext", "storage",
            os.path.join(self.fake_repo, "storage"))
        by_format, excluded = replay.discover_sessions(store)
        self.assertEqual(by_format["opencode"], [])
        self.assertGreater(excluded, 0)

    def test_symlinked_db_excluded_and_counted(self):
        store = self.external_store(
            "ext", "opencode.db",
            os.path.join(self.fake_repo, "opencode.db"))
        by_format, excluded = replay.discover_sessions(store)
        self.assertEqual(by_format["opencode"], [])
        self.assertGreater(excluded, 0)

    def test_default_store_symlinked_storage_excluded(self):
        store = self.external_store(
            "ext", "storage",
            os.path.join(self.fake_repo, "storage"))
        empty = os.path.join(self.tmp.name, "empty")
        os.makedirs(empty)
        stores = {
            "claude-code": (empty, "*/*.jsonl"),
            "codex": (empty, "**/*.jsonl"),
            "codex-archived": (empty, "**/*.jsonl"),
            "opencode": (store, "storage/session/**/*.json"),
        }
        with mock.patch.object(replay, "store_dirs",
                               return_value=stores):
            by_format, excluded = replay.discover_sessions(None)
        self.assertEqual(by_format["opencode"], [])
        self.assertGreater(excluded, 0)


if __name__ == "__main__":
    unittest.main()
