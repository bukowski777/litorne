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
    def test_session_reset_only_in_explicit_fixed_build(self):
        reset = build.PATCHES / "session-reset.patch"
        with tempfile.TemporaryDirectory() as work, patch.object(build.subprocess, "run") as run, \
                patch.object(Path, "read_bytes"), patch.object(build, "verify"):
            source = Path(work)
            for name, fixed in [("default", False), ("fixed", True)]:
                build.checkout(source, source / name, fixed_dflash_costs=fixed)
                self.assertFalse(any(reset in call.args[0] for call in run.call_args_list))
            with self.assertRaises(ValueError):
                build.checkout(source, source / "unsupported", session_reset=True)
            self.assertFalse((source / "unsupported").exists())
            build.checkout(source, source / "f", fixed_dflash_costs=True, session_reset=True)
            self.assertTrue(reset.is_file())
            self.assertIn(build.PATCHES / "fixed-dflash-costs.patch", run.call_args_list[-2].args[0])
            self.assertEqual(run.call_args.args[0][-3:], ["apply", "--whitespace=error-all", reset])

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

    def test_fixed_cost_patch_is_opt_in_and_applied_last(self):
        fixed = build.PATCHES / "fixed-dflash-costs.patch"
        self.assertTrue(fixed.is_file())
        with tempfile.TemporaryDirectory() as work, patch.object(build.subprocess, "run") as run, \
                patch.object(Path, "read_bytes"), patch.object(build, "verify"):
            source = Path(work)
            build.checkout(source, source / "normal")
            self.assertFalse(any(fixed in call.args[0] for call in run.call_args_list))
            run.reset_mock()
            build.checkout(source, source / "fixed", fixed_dflash_costs=True)
            self.assertEqual(run.call_args.args[0][-3:], ["apply", "--whitespace=error-all", fixed])
            self.assertIn(build.PATCHES / "system-checkpoint.patch", run.call_args_list[-2].args[0])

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
