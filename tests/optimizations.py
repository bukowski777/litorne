"""Offline tests for the optional Fieldfare build. No tokenizer or model needed."""

from collections import Counter
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "optimizations"))
import build  # noqa: E402


class Optimizations(unittest.TestCase):
    def test_merge_keeps_prefix_ties_and_stock_fallback(self):
        # 70,009 and 70,004 tie. The first one seen wins.
        counts = Counter([70_009, 70_004, 70_006, 70_006, 2, 2, 2, 70_003])
        stock = list(range(65_536))
        ids = build.merge(stock, counts)
        self.assertEqual(ids[:16_384], stock[:16_384])
        self.assertEqual(ids[16_384:16_389], [70_006, 70_009, 70_004, 70_003, 16_384])
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(ids), len(stock))

    def test_reads_sentence_text_only_in_order(self):
        corpus = b"# sent_id = 1\n# text = Bonjour !\n1\tBonjour\n\n# text = Le caf\xc3\xa9.\n"
        self.assertEqual(build.sentences(corpus), ["Bonjour !", "Le café."])

    def test_modified_inputs_and_wrong_ranking_fail_closed(self):
        for digest in (build.CORPUS, build.TOKENIZER, build.STOCK, build.LOCK, build.RANKING):
            with self.subTest(digest=digest), self.assertRaisesRegex(ValueError, "SHA-256"):
                build.verify(b"changed", digest, "sample")

    def test_existing_destination_is_untouched(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            sentinel = folder / "existing"
            sentinel.write_bytes(b"untouched")
            with patch.object(build.subprocess, "run") as run, self.assertRaises(FileExistsError):
                build.checkout(folder, folder)
            run.assert_not_called()
            self.assertEqual(sentinel.read_bytes(), b"untouched")

    def test_unrelated_local_repository_cannot_supply_the_build(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            source = folder / "source"
            subprocess.run(["git", "init", "-q", source], check=True)
            (source / "Package.swift").write_text("uncommitted")
            with self.assertRaises(subprocess.CalledProcessError):
                build.checkout(source, folder / "out")
            self.assertFalse((folder / "out/Package.swift").exists())
            self.assertEqual((source / "Package.swift").read_text(), "uncommitted")

    def test_inherited_git_directory_cannot_redirect_checkout(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            source = folder / "source"
            subprocess.run(["git", "init", "-q", source], check=True)
            other = folder / "unrelated.git"
            with patch.dict(os.environ, {"GIT_DIR": str(other)}):
                with self.assertRaises(subprocess.CalledProcessError):
                    build.checkout(source, folder / "build")
            self.assertFalse(other.exists())


if __name__ == "__main__":
    unittest.main()
