#!/usr/bin/env python3
"""Regression tests for dedup_corpus recall verification.

Substituting the recalled block back at its reference (even one
embedded inside a larger paragraph) must reconstruct the
corresponding dedup-off response exactly. Hash and size
alone would also pass a different corpus block
substituted at that position.

Run: python3 benchmark/test_dedup_corpus.py
"""
import importlib.util
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
# dedup_corpus reads its binary path from sys.argv[1] at import;
# hide this test runner's own arguments for the import only, then
# restore them so unittest.main() still sees flags/test names.
_saved_argv = sys.argv
sys.argv = [sys.argv[0]]
try:
    spec = importlib.util.spec_from_file_location(
        "dedup_corpus", os.path.join(HERE, "dedup_corpus.py"))
    corpus = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(corpus)
finally:
    sys.argv = _saved_argv

BLOCK = ("shared block line with enough words to matter.\n" * 40).rstrip("\n")
OTHER = ("other block line with enough words to matter.\n" * 40).rstrip("\n")


def stub_binary(directory, recall_text, ref_block=BLOCK):
    """Fake bloodwall: hook emits one embedded reference to
    ref_block, recall prints recall_text."""
    hash_ = corpus.block_hash(ref_block.encode())
    reference = ("[bloodwall dedup: repeated block %s (%d bytes) "
                 "omitted; recall: bloodwall recall %s]"
                 % (hash_, len(ref_block.encode()), hash_))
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
    def run_collect(self, recall_text, ref_block=BLOCK, expected=None):
        with tempfile.TemporaryDirectory() as directory:
            corpus.BIN = stub_binary(directory, recall_text, ref_block)
            payload = corpus.bash("whatever")
            if expected is None:
                # The reference is embedded inside a larger
                # paragraph; substituting BLOCK back must
                # reconstruct this corresponding response.
                expected = [{"stdout": "prefix " + BLOCK + " suffix",
                             "stderr": "", "interrupted": False,
                             "isImage": False}]
            return corpus.run_sequence([payload], True, expected)

    def test_embedded_reference_reconstructs_corresponding_response(self):
        result = self.run_collect(BLOCK)
        self.assertEqual(result["references"], 1)
        self.assertTrue(result["recalled_ok"])

    def test_wrong_block_recall_fails(self):
        result = self.run_collect(OTHER)
        self.assertEqual(result["references"], 1)
        self.assertFalse(result["recalled_ok"])

    def test_substituted_corpus_block_fails(self):
        # Reference and recall both name OTHER, which is a real
        # corpus block (second dedup-off response) with matching
        # hash and size; only reconstruction of the corresponding
        # first response, where BLOCK belongs, can reject it.
        expected = [{"stdout": "prefix " + BLOCK + " suffix",
                     "stderr": "", "interrupted": False,
                     "isImage": False},
                    {"stdout": OTHER, "stderr": "",
                     "interrupted": False, "isImage": False}]
        result = self.run_collect(OTHER, ref_block=OTHER,
                                  expected=expected)
        self.assertEqual(result["references"], 1)
        self.assertFalse(result["recalled_ok"])

    def test_block_hash_matches_store_key_shape(self):
        self.assertRegex(corpus.block_hash(b"x"), r"^[0-9a-f]{32}$")


if __name__ == "__main__":
    unittest.main()
