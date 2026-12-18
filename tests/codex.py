"""Live read-only tool round trip. Requires the real Codex CLI, model and launcher."""

import argparse
import json
from pathlib import Path
import secrets
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--backend", type=Path, required=True)
args = parser.parse_args()
cmd = ["/usr/bin/python3", "-I", ROOT / "launch.py", "--backend", args.backend.resolve(strict=True),
       "--json", "Utilise exec_command pour exécuter cat preuve.txt, puis réponds uniquement par le "
                 "contenu exact de ce fichier. Ne devine jamais."]
with tempfile.TemporaryDirectory() as work:
    proof = secrets.token_hex(8)
    (Path(work) / "preuve.txt").write_text(proof + "\n")
    start = time.monotonic()
    proc = subprocess.Popen(cmd, cwd=work, stdout=subprocess.PIPE, text=True)
    try:
        log, _ = proc.communicate(timeout=180)
    except subprocess.TimeoutExpired:
        proc.terminate()
        proc.wait(timeout=20)
        raise
    entries = [json.loads(line) for line in log.splitlines()]
    items = [e["item"] for e in entries if e["type"] == "item.completed"]
    ran = any(item["type"] == "command_execution" and item["exit_code"] == 0
              and item["aggregated_output"].strip() == proof for item in items)
    if (proc.returncode or not ran or items[-1].get("text", "").strip() != proof
            or entries[-1]["type"] != "turn.completed"):
        raise SystemExit("FAIL: missing command, incorrect result or incomplete turn")
    print(json.dumps({"passed": True, "cold_seconds": time.monotonic() - start,
                      "usage": entries[-1]["usage"]}))
