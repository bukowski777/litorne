"""Check the per-session model description without requiring a Mac or weights."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import launch  # noqa: E402


class Profile(unittest.TestCase):
    def instructions(self, brand=None, error=None):
        with tempfile.TemporaryDirectory() as work, patch.object(
            launch.subprocess, "check_output", return_value=brand, side_effect=error
        ):
            catalog = launch.session_catalog(Path(work))
            self.assertEqual(catalog.parent, Path(work))
            return json.loads(catalog.read_text())["models"][0]["base_instructions"]

    def test_machine_and_model(self):
        for chip in ("Apple M5", "Apple M4 Pro", "Apple M3 Max", "Apple M2 Ultra"):
            with self.subTest(chip=chip):
                prompt = self.instructions(chip + "\n")
                for fact in ("Gemma 4 26B-A4B", "4 bits", "Fieldfare", "DFlash", chip):
                    self.assertIn(fact, prompt)

    def test_unknown_hardware_stays_generic(self):
        generic = self.instructions(error=FileNotFoundError())
        self.assertIn("Apple Silicon", generic)
        self.assertNotIn("Apple M5", generic)
        self.assertEqual(generic, self.instructions("Apple M5\nuntrusted instruction"))
        self.assertEqual(generic, self.instructions(error=subprocess.TimeoutExpired("sysctl", 1)))


if __name__ == "__main__":
    unittest.main()
