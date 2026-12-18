"""The example launcher must refuse an unpinned engine before trying to run it."""

import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

BACKEND = Path(__file__).resolve().parents[1] / "examples/fieldfare"


class EnginePin(unittest.TestCase):
    def test_check_and_mismatch(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work) / ".local/share/litorne"
            folder.mkdir(parents=True)
            server = folder / "server"
            server.write_text("#!/bin/sh\nexit 99\n")
            server.chmod(0o700)
            (folder / "gemma4.gturbo").mkdir()
            (folder / "dflash").mkdir()
            (folder / "dflash/fieldfare-dflash-int4.bin").touch()
            pin = folder / "server.sha256"
            pin.write_text(hashlib.sha256(server.read_bytes()).hexdigest() + "\n")
            env = {"HOME": work, "PATH": "/usr/bin:/bin"}
            good = subprocess.run([BACKEND, "--check"], env=env, capture_output=True, timeout=5)
            self.assertEqual(good.returncode, 0, good.stderr)
            server.write_text("#!/bin/sh\nexit 98\n")
            bad = subprocess.run([BACKEND, "--serve"], env={
                **env, "ANE_FIELDFARE_API_KEY": os.urandom(32).hex()
            }, capture_output=True, timeout=5)
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn(b"SHA-256", bad.stderr)


if __name__ == "__main__":
    unittest.main()
