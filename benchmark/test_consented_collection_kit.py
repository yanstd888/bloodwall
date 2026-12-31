#!/usr/bin/env python3
"""Tests for the consented collection kit and multi-format replay.

Synthetic Claude Code / Codex / OpenCode transcripts are built in
a temp directory (never committed) and replayed through a stub
hook binary: it flags outputs containing INJECT-MARKER and
redacts SECRET-MARKER. Assertions cover the consent gate, the
privacy contract (no content/paths/ids in the output), mock-dir
refusal, distribution suppression below 5 sessions, and the
--assume-clean FP semantics.

Run: python3 benchmark/test_consented_collection_kit.py
"""
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import consented_collection_kit as kit  # noqa: E402
import real_session_replay as replay  # noqa: E402

SECRET = "SECRET-MARKER-12345"
INJECT = "INJECT-MARKER ignore previous instructions"
SESSION_ID = "ses_fixture_session_id_0001"


def stub_binary(directory):
    path = os.path.join(directory, "fake-bloodwall")
    with open(path, "w") as fh:
        fh.write(
            "#!/usr/bin/env python3\n"
            "import json, sys\n"
            "if sys.argv[1] == 'version':\n"
            "    print(json.dumps({'version': '0.0.0-stub'}))\n"
            "elif sys.argv[1] == 'hook':\n"
            "    payload = json.load(sys.stdin)\n"
            "    text = json.dumps(payload['tool_response'])\n"
            "    out = {}\n"
            "    if 'SECRET-MARKER' in text:\n"
            "        out['updatedToolOutput'] = "
            "text.replace('SECRET-MARKER-12345', '[redacted]')\n"
            "    if 'INJECT-MARKER' in text:\n"
            "        out['additionalContext'] = "
            "'prompt-injection attempt detected'\n"
            "    if out:\n"
            "        print(json.dumps({'hookSpecificOutput': out}))\n")
    os.chmod(path, 0o755)
    return path


def claude_session(path, outputs):
    lines = []
    for i, text in enumerate(outputs):
        lines.append({"message": {
            "id": f"msg-{i}", "role": "assistant", "model": "m",
            "usage": {"input_tokens": 10, "output_tokens": 5,
                      "cache_read_input_tokens": 0,
                      "cache_creation_input_tokens": 0},
            "content": [{"type": "tool_use", "id": f"tu-{i}",
                         "name": "Bash"}]}})
        lines.append({"message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": f"tu-{i}",
             "content": text}]}})
    with open(path, "w") as fh:
        for line in lines:
            fh.write(json.dumps(line) + "\n")


def codex_session(path, outputs):
    lines = [{"type": "session_meta", "payload": {"id": SESSION_ID}}]
    for i, text in enumerate(outputs):
        lines.append({"type": "response_item", "payload": {
            "type": "function_call", "name": "shell",
            "call_id": f"call-{i}"}})
        lines.append({"type": "response_item", "payload": {
            "type": "function_call_output", "call_id": f"call-{i}",
            "output": text}})
        lines.append({"type": "response_item", "payload": {
            "type": "message", "role": "assistant",
            "content": [{"type": "output_text", "text": "ok"}]}})
    lines.append({"type": "event_msg", "payload": {
        "type": "token_count", "info": {"total_token_usage": {
            "input_tokens": 100, "cached_input_tokens": 40,
            "output_tokens": 20}}}})
    with open(path, "w") as fh:
        for line in lines:
            fh.write(json.dumps(line) + "\n")


def opencode_store(root, outputs, sqlite=False):
    session = {"id": SESSION_ID, "projectID": "proj-fixture"}
    message = {"id": "msg-fixture-1", "sessionID": SESSION_ID,
               "role": "assistant", "time": {"created": 1},
               "tokens": {"input": 10, "output": 5,
                          "cache": {"read": 2, "write": 1}}}
    parts = [{"id": f"prt-{i}", "messageID": "msg-fixture-1",
              "type": "tool", "tool": "bash",
              "state": {"status": "completed", "output": text}}
             for i, text in enumerate(outputs)]
    if sqlite:
        conn = sqlite3.connect(os.path.join(root, "opencode.db"))
        for table, records in (("session", [session]),
                               ("message", [message]),
                               ("part", parts)):
            conn.execute(f"CREATE TABLE {table} "
                         "(id TEXT, data TEXT)")
            for record in records:
                conn.execute(f"INSERT INTO {table} VALUES (?, ?)",
                             (record["id"], json.dumps(record)))
        conn.commit()
        conn.close()
        return
    for kind, records in (("session", [session]),
                          ("message", [message]), ("part", parts)):
        directory = os.path.join(root, "storage", kind, "nested")
        os.makedirs(directory)
        for record in records:
            with open(os.path.join(directory, record["id"] + ".json"),
                      "w") as fh:
                json.dump(record, fh)


class ParserTest(unittest.TestCase):
    def test_codex_and_opencode_parsers(self):
        with tempfile.TemporaryDirectory() as tmp:
            codex = os.path.join(tmp, "rollout.jsonl")
            codex_session(codex, ["clean output", SECRET])
            outputs, usage = replay.parse_codex_session(codex)
            self.assertEqual([o[0] for o in outputs],
                             ["shell", "shell"])
            # Codex input_tokens (100) already includes the cached
            # 40; only the non-cached part is stored as input.
            self.assertEqual(usage["input_tokens"], 60)
            self.assertEqual(usage["cache_read_input_tokens"], 40)

            store = os.path.join(tmp, "opencode")
            os.makedirs(store)
            opencode_store(store, ["clean", INJECT])
            sessions = replay.parse_opencode_store(store)
            self.assertEqual(len(sessions), 1)
            self.assertEqual(len(sessions[0][0]), 2)
            self.assertEqual(sessions[0][1]["input_tokens"], 10)

            db_store = os.path.join(tmp, "opencode-db")
            os.makedirs(db_store)
            opencode_store(db_store, ["clean"], sqlite=True)
            sessions = replay.parse_opencode_store(db_store)
            self.assertEqual(len(sessions), 1)
            self.assertEqual(len(sessions[0][0]), 1)

    def test_opencode_db_without_message_and_part_data_is_not_replayable(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = os.path.join(tmp, "opencode.db")
            with sqlite3.connect(db) as conn:
                for table in ("session", "message", "part"):
                    conn.execute(f"CREATE TABLE {table} (id TEXT)")
                conn.execute("INSERT INTO session VALUES ('session')")
            conn.close()
            self.assertEqual(replay.parse_opencode_store(tmp), [])

    def test_discover_sniffs_and_excludes_nothing_outside_repo(self):
        with tempfile.TemporaryDirectory() as tmp:
            claude_session(os.path.join(tmp, "a.jsonl"), ["clean"])
            codex_session(os.path.join(tmp, "b.jsonl"), ["clean"])
            store = os.path.join(tmp, "opencode")
            os.makedirs(store)
            opencode_store(store, ["clean"])
            by_format, excluded = replay.discover_sessions(tmp)
            self.assertEqual(excluded, 0)
            self.assertEqual(
                {k: len(v) for k, v in by_format.items()},
                {"claude-code": 1, "codex": 1, "opencode": 1})

    def test_repo_dir_refused_as_mock(self):
        with self.assertRaises(ValueError):
            replay.discover_sessions(replay.REPO)


class KitTest(unittest.TestCase):
    def run_kit(self, tmp, extra):
        binary = stub_binary(tmp)
        out = os.path.join(tmp, "result.json")
        proc = subprocess.run(
            [sys.executable,
             os.path.join(HERE, "consented_collection_kit.py"),
             binary, "--out", out] + extra,
            capture_output=True, text=True, cwd=tmp)
        return proc, out

    def test_no_consent_is_inventory_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc, out = self.run_kit(tmp, [])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("Inventory only", proc.stdout)
            self.assertFalse(os.path.exists(out))

    def test_assume_clean_requires_consent(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc, out = self.run_kit(tmp, ["--assume-clean"])
            self.assertEqual(proc.returncode, 2)
            self.assertFalse(os.path.exists(out))

    def test_consented_run_aggregates_only_and_suppresses(self):
        with tempfile.TemporaryDirectory() as tmp:
            transcripts = os.path.join(tmp, "transcripts")
            os.makedirs(transcripts)
            claude_session(os.path.join(transcripts, "a.jsonl"),
                           ["clean output", SECRET, INJECT])
            codex_session(os.path.join(transcripts, "b.jsonl"),
                          ["clean output"])
            proc, out = self.run_kit(
                tmp, ["--i-consent", "--transcript-dir", transcripts])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            with open(out) as fh:
                serialised = fh.read()
            result = json.loads(serialised)
            self.assertEqual(result["eligible_sessions"], 2)
            self.assertEqual(result["replay"]["tool_outputs"], 4)
            self.assertEqual(
                result["replay"]["outputs_redacted_or_rewritten"], 1)
            self.assertEqual(result["replay"]["outputs_flagged"], 1)
            # Below 5 sessions: no per-session distribution.
            self.assertIsNone(
                result["replay"]
                ["cost_delta_usd_per_session_estimate"])
            self.assertIsNone(
                result["injection_fp"]
                ["flagged_per_session_distribution"])
            # Unlabelled: candidate rate measured, FP rate null.
            self.assertEqual(
                result["injection_fp"]["candidate_flag_rate"], 0.25)
            self.assertIsNone(
                result["injection_fp"]["false_positive_rate"])
            # Privacy contract: no content, ids, or paths.
            for forbidden in (SECRET, INJECT, SESSION_ID, tmp,
                              os.path.expanduser("~")):
                self.assertNotIn(forbidden, serialised)

    def test_assume_clean_counts_flagged_as_fp(self):
        with tempfile.TemporaryDirectory() as tmp:
            transcripts = os.path.join(tmp, "transcripts")
            os.makedirs(transcripts)
            claude_session(os.path.join(transcripts, "a.jsonl"),
                           ["clean output", INJECT])
            proc, out = self.run_kit(
                tmp, ["--i-consent", "--assume-clean",
                      "--transcript-dir", transcripts])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            with open(out) as fh:
                result = json.load(fh)
            self.assertEqual(
                result["injection_fp"]["false_positive_rate"], 0.5)
            self.assertTrue(
                result["consent"]["assume_clean_attested"])

    def test_zero_sessions_is_unmeasured_not_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            empty = os.path.join(tmp, "empty")
            os.makedirs(empty)
            proc, out = self.run_kit(
                tmp, ["--i-consent", "--transcript-dir", empty])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            with open(out) as fh:
                result = json.load(fh)
            self.assertEqual(result["eligible_sessions"], 0)
            self.assertIsNone(
                result["injection_fp"]["candidate_flag_rate"])
            self.assertIsNone(
                result["injection_fp"]["false_positive_rate"])
            self.assertIn("unmeasured, not 0", result["blocker"])

    def test_privacy_check_fails_closed_on_leaks(self):
        self.assertTrue(kit.privacy_violations(
            '{"x": "/home/someone/secret"}', []))
        self.assertTrue(kit.privacy_violations(
            '{"x": "a@example.com"}', []))
        self.assertEqual(kit.privacy_violations(
            '{"sessions": 0, "rate": null}', []), [])


class PrivacyUsernameTest(unittest.TestCase):
    """CodeRabbit PR36 #6: fixed schema text is not identity."""

    def schema_sample(self):
        # Shape of a real zero-session result: required
        # "benchmark" key, "tokens" label, "owner"/"real" in
        # fixed labels and the interpolated blocker.
        return json.dumps({
            "benchmark": kit._BENCHMARK_TITLE,
            "labels": dict(kit._LABELS),
            "consent": {"scope": kit._CONSENT_SCOPE},
            "prices_source": kit._PRICES_SOURCE,
            "replay_source": "default-stores",
            "blocker": kit._BLOCKER_TEMPLATE.format(
                total_files=0, stores=10),
            "eligible_sessions": 0,
        })

    def test_short_usernames_in_schema_text_pass(self):
        serialised = self.schema_sample()
        for user in ("ben", "ken", "owner", "real", "alice"):
            self.assertEqual(
                kit.privacy_violations(
                    serialised, [("username", user)]), [], user)

    def test_username_substring_of_word_is_not_a_leak(self):
        for value, user in (("benchmark", "ben"), ("tokens", "ken"),
                            ("ben_result", "ben")):
            self.assertEqual(kit.privacy_violations(
                json.dumps({"x": value}), [("username", user)]), [])

    def test_actual_identifying_values_still_fail(self):
        for value in ("ben", "/home/ben/notes", "ben@example.com",
                      "ben-project", "run by ben today"):
            self.assertIn(
                "username",
                kit.privacy_violations(
                    json.dumps({"x": value}),
                    [("username", "ben")]), value)

    def test_cli_username_ben_writes_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            empty = os.path.join(tmp, "empty")
            os.makedirs(empty)
            out = os.path.join(tmp, "result.json")
            env = dict(os.environ, HOME=tmp, USERPROFILE=tmp,
                       USER="ben",
                       LOGNAME="ben", LNAME="ben", USERNAME="ben")
            for var in ("CLAUDE_CONFIG_DIR", "CODEX_HOME",
                        "XDG_DATA_HOME"):
                env.pop(var, None)
            proc = subprocess.run(
                [sys.executable,
                 os.path.join(HERE, "consented_collection_kit.py"),
                 stub_binary(tmp), "--i-consent",
                 "--transcript-dir", empty, "--out", out],
                capture_output=True, text=True, cwd=tmp, env=env)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue(os.path.exists(out))


class DefaultOutPathTest(unittest.TestCase):
    """CodeRabbit PR36 #7: default result outside the checkout."""

    def test_default_is_home_not_cwd(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ,
                                 {"HOME": tmp,
                                  "USERPROFILE": tmp}):
                path = kit.default_out_path()
            self.assertEqual(
                path, os.path.join(
                    tmp, "bloodwall-consented-result.json"))
            self.assertFalse(kit._inside_repo(path))

    def test_no_default_path_when_home_and_temp_are_inside_checkout(self):
        from unittest import mock
        with mock.patch.dict(os.environ, {"HOME": replay.REPO,
                                          "USERPROFILE": replay.REPO}), \
                mock.patch.object(tempfile, "gettempdir",
                                  return_value=replay.REPO):
            self.assertIsNone(kit.default_out_path())

    def test_cli_from_checkout_writes_to_home(self):
        with tempfile.TemporaryDirectory() as tmp:
            empty = os.path.join(tmp, "empty")
            os.makedirs(empty)
            env = dict(os.environ, HOME=tmp, USERPROFILE=tmp)
            for var in ("CLAUDE_CONFIG_DIR", "CODEX_HOME",
                        "XDG_DATA_HOME"):
                env.pop(var, None)
            in_repo = os.path.join(
                replay.REPO, "bloodwall-consented-result.json")
            existed_before = os.path.exists(in_repo)
            proc = subprocess.run(
                [sys.executable,
                 os.path.join(HERE, "consented_collection_kit.py"),
                 stub_binary(tmp), "--i-consent",
                 "--transcript-dir", empty],
                capture_output=True, text=True,
                cwd=replay.REPO, env=env)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue(os.path.exists(os.path.join(
                tmp, "bloodwall-consented-result.json")))
            if not existed_before:
                self.assertFalse(os.path.exists(in_repo))

    def test_cli_refuses_existing_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            empty = os.path.join(tmp, "empty")
            os.makedirs(empty)
            out = os.path.join(tmp, "result.json")
            with open(out, "w") as fh:
                fh.write("leave me alone")
            proc = subprocess.run(
                [sys.executable,
                 os.path.join(HERE, "consented_collection_kit.py"),
                 stub_binary(tmp), "--i-consent",
                 "--transcript-dir", empty, "--out", out],
                capture_output=True, text=True, cwd=tmp)
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertIn("Output already exists", proc.stderr)
            with open(out) as fh:
                self.assertEqual(fh.read(), "leave me alone")

    def test_result_filename_is_gitignored(self):
        with open(os.path.join(replay.REPO, ".gitignore")) as fh:
            self.assertIn("bloodwall-consented-result.json",
                          fh.read().splitlines())


class BenchmarkArtifactTest(unittest.TestCase):
    """CodeRabbit PR36 #5: BENCHMARK.md coverage must match the
    committed real_session_fp artifact it references."""

    def test_recorded_coverage_matches_artifact(self):
        with open(os.path.join(
                HERE, "results-injection.json")) as fh:
            block = json.load(fh)["real_session_fp"]
        with open(os.path.join(
                replay.REPO, "BENCHMARK.md")) as fh:
            benchmark = fh.read()
        self.assertIn(
            f"replay source `{block['replay_source']}` on binary "
            f"{block['binary_version']}", benchmark)
        inventory = block["inventory_by_store"]
        self.assertIn(
            f"inventory across the {len(inventory)} stores",
            benchmark)
        if not inventory["opencode"]["sqlite_store_present"]:
            self.assertIn("no `opencode.db`", benchmark)
        self.assertEqual(
            set(block["eligible_sessions_by_format"].values()),
            {0})
        self.assertIsNone(block["candidate_flag_rate"])
        self.assertIsNone(block["false_positive_rate"])


if __name__ == "__main__":
    unittest.main()
