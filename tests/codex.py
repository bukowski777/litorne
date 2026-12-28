"""Test a real Codex tool call on synthetic files, optionally verifying a write."""

import argparse
import json
from pathlib import Path
import secrets
import shlex
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
parser.add_argument("--backend", type=Path, required=True)
parser.add_argument("--workspace-write", action="store_true", help="Verify a copy in a temporary project")
parser.add_argument("--thinking", action="store_true", help="Require native Thinking token usage")
args = parser.parse_args()
flags = ["--workspace-write"] if args.workspace_write else []
if args.thinking:
    flags.append("--thinking")
command = "cat preuve.txt | tee copie.txt" if args.workspace_write else "cat preuve.txt"
cmd = ["/usr/bin/python3", "-I", ROOT / "launch.py", "--backend", args.backend.resolve(strict=True),
       *flags, "--json", f"Utilise exec_command pour exécuter {command}, puis réponds uniquement par le "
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
    calls = [item for item in items if item["type"] == "command_execution"]
    ran = any(item["exit_code"] == 0 and item["aggregated_output"].strip() == proof for item in calls)
    if not args.workspace_write:
        # Codex renders the argv of the configured shell around the actual command.
        argv = shlex.split(calls[0]["command"]) if len(calls) == 1 else []
        ran = ran and (argv == ["cat", "preuve.txt"] or (
            len(argv) == 3 and Path(argv[0]).name == "zsh"
            and argv[1] in ("-c", "-lc") and argv[2] == command))
    if (proc.returncode or not ran or items[-1].get("text", "").strip() != proof
            or entries[-1]["type"] != "turn.completed"):
        raise SystemExit("FAIL: missing command, incorrect result or incomplete turn")
    if args.thinking and entries[-1]["usage"].get("reasoning_output_tokens", 0) <= 0:
        raise SystemExit("FAIL: no Thinking tokens reported by Codex")
    copy = Path(work) / "copie.txt"
    if args.workspace_write and (copy.is_symlink() or not copy.is_file() or copy.read_text() != proof + "\n"):
        raise SystemExit("FAIL: missing or incorrect workspace copy")
    print(json.dumps({"passed": True, "workspace_write": args.workspace_write,
                      "cold_seconds": time.monotonic() - start,
                      "usage": entries[-1]["usage"]}))
