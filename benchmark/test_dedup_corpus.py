#!/usr/bin/env python3
"""Regression tests for dedup_corpus recall verification.

A reference must verify against the full dedup-off corpus: the
block may sit at a different paragraph index than the reference,
and the reference may be embedded inside a larger paragraph.
The old same-index fullmatch check missed both (vacuous pass).

Run: python3 benchmark/test_dedup_corpus.py
"""
import importlib.util
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = [sys.argv[0]]
spec = importlib.util.spec_from_file_location(
    "dedup_corpus", os.path.join(HERE, "dedup_corpus.py"))
corpus = importlib.util.module_from_spec(spec)
spec.loader.exec_module(corpus)

BLOCK = ("shared block line with enough words to matter.\n" * 40).rstrip("\n")
OTHER = ("other block line with enough words to matter.\n" * 40).rstrip("\n")


def stub_binary(directory, recall_text):
    """Fake bloodwall: hook emits one embedded reference, recall
    prints recall_text."""
    hash_ = corpus.block_hash(BLOCK.encode())
    reference = ("[bloodwall dedup: repeated block %s (%d bytes) "
                 "omitted; recall: bloodwall recall %s]"
                 % (hash_, len(BLOCK.encode()), hash_))
    updated = {"stdout": "prefix " + reference + " suffix",
               "stderr": "", "interrupted": False, "isImage": False}
    hook_out = json.dumps({"hookSpecificOutput": {
        "hookEventName": "PostToolUse",
        "updatedToolOutput": updated,
        "additionalContext": "note"}})
    path = os.path.join(directory, "fake-bloodwall")
    with open(path, "w") as fh:
        fh.write("#!/usr/bin/env python3\n"
                 "import sys\n"
                 "if sys.argv[1] == 'hook':\n"
                 "    sys.stdin.read()\n"
                 "    print(%r)\n"
                 "elif sys.argv[1] == 'recall':\n"
                 "    sys.stdout.write(%r)\n" % (hook_out, recall_text))
    os.chmod(path, 0o755)
    return path


class RecallVerificationTest(unittest.TestCase):
    def run_collect(self, recall_text):
        with tempfile.TemporaryDirectory() as directory:
            corpus.BIN = stub_binary(directory, recall_text)
            payload = corpus.bash("whatever")
            # BLOCK is paragraph 1 of the first expected output;
            # the reference is embedded in a different output
            # shape entirely. Full-corpus verification must
            # still find and check it.
            expected = [{"stdout": OTHER + "\n\n" + BLOCK,
                         "stderr": "", "interrupted": False,
                         "isImage": False}]
            return corpus.run_sequence([payload], True, expected)

    def test_embedded_reference_verified_against_full_corpus(self):
        result = self.run_collect(BLOCK)
        self.assertEqual(result["references"], 1)
        self.assertTrue(result["recalled_ok"])

    def test_wrong_block_recall_fails(self):
        result = self.run_collect(OTHER)
        self.assertEqual(result["references"], 1)
        self.assertFalse(result["recalled_ok"])

    def test_block_hash_matches_store_key_shape(self):
        self.assertRegex(corpus.block_hash(b"x"), r"^[0-9a-f]{32}$")


if __name__ == "__main__":
    unittest.main()
