"""Time three Codex requests with a real file read on a warm local engine."""

import argparse
import hashlib
import json
import os
from pathlib import Path
from statistics import median
import subprocess
import sys
import tempfile
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
TASK = ("Lis la consigne dans question.txt avec exec_command en exécutant cat question.txt "
        "puis réponds directement à la consigne. Aucun autre outil. Ne modifie aucun fichier.")


def measure(log, seconds):
    events = [json.loads(line) for line in log.splitlines()]
    items = [e["item"] for e in events if e["type"] == "item.completed"]
    commands = [i for i in items if i["type"] == "command_execution"]
    messages = [i["text"] for i in items if i["type"] == "agent_message"]
    if (not events or events[-1]["type"] != "turn.completed" or len(commands) != 1
            or commands[0].get("exit_code") != 0 or "CSV" not in commands[0]["aggregated_output"]
            or not messages or not all(k in messages[-1] for k in ("def ", "unittest", "Decimal"))):
        raise ValueError("Missing file read or expected code markers.")
    usage = events[-1]["usage"]
    return {"wall_s": seconds, "usage": usage, "tps_with_cli_and_tools": usage["output_tokens"] / seconds,
            "answer_sha256": hashlib.sha256(messages[-1].encode()).hexdigest()}


def run(work, prompt, workspace_write, mcp_config=None):
    flags = ["--workspace-write"] if workspace_write else []
    if mcp_config:
        flags += ["--mcp-config", mcp_config]
    start = perf_counter()
    proc = subprocess.Popen([ROOT / "launch.py", "--connect", *flags, "--json", prompt], cwd=work,
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True)
    try:
        log, _ = proc.communicate(timeout=180)
    except subprocess.TimeoutExpired:
        proc.terminate()
        proc.wait(timeout=15)
        raise
    seconds = perf_counter() - start
    if proc.returncode:
        raise ValueError("Codex failed. Check the local server and LITORNE_API_KEY.")
    return log, seconds


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--workspace-write", action="store_true",
                        help="Use the write-enabled client with the same read-only workload")
    parser.add_argument("--mcp-config", type=Path, help="Trusted MCP JSON for every client")
    args = parser.parse_args()
    if not os.environ.get("LITORNE_API_KEY"):
        raise ValueError("Set LITORNE_API_KEY and start the server with --serve.")
    mcp = args.mcp_config.resolve() if args.mcp_config else None
    prompt = (ROOT / "tests/workload.txt").read_text().strip()
    with tempfile.TemporaryDirectory(dir=ROOT / "target") as work:
        (Path(work) / "question.txt").write_text(prompt)
        run(work, "Réponds uniquement par le résultat de 37 × 19 − 14. Aucun outil.", args.workspace_write, mcp)
        results = [measure(*run(work, TASK, args.workspace_write, mcp)) for _ in range(3)]
    speed = median(row["tps_with_cli_and_tools"] for row in results)
    print(json.dumps({"runs": results, "median_e2e_tps": speed, "target_tps": 50,
                      "workspace_write": args.workspace_write, "passed": speed >= 50}, indent=2))
    return 0 if speed >= 50 else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, subprocess.TimeoutExpired) as error:
        sys.exit(str(error))
