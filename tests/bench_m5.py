"""One local, authenticated M5 trial per invocation. See docs/experiments.md."""
import argparse
import hashlib
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import re
import secrets
import socket
import subprocess as sp
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
HOME = Path.home() / ".local/share/litorne"
MODEL = "gemma-4-26b-a4b-it"
clock = time.perf_counter


def sha(data):
    return hashlib.sha256(data).hexdigest()


def swap():
    return float(re.search(r"used =\s*([\d.]+)M", sp.check_output(
        ["sysctl", "vm.swapusage"], text=True)).group(1))


def api(port, key, path, body=None):
    connection = HTTPConnection("127.0.0.1", port, timeout=180)
    try:
        connection.request("POST" if body else "GET", "/v1/" + path,
                           json.dumps(body) if body else None,
                           {"Authorization": "Bearer " + key, "Content-Type": "application/json"})
        response = connection.getresponse()
        data = response.read()
        if response.status != 200:
            raise RuntimeError(f"{path} returned {response.status}")
        return json.loads(data)
    finally:
        connection.close()


def start(children, command, port, key, env, log=sp.DEVNULL):
    proc = sp.Popen(command, env=env, stdin=sp.DEVNULL, stdout=sp.DEVNULL, stderr=log)
    children.append(proc)
    for _ in range(300):
        if proc.poll() is not None:
            raise RuntimeError(f"server exit {proc.returncode} on {port}")
        try:
            if api(port, key, "models")["data"][0]["id"] == MODEL:
                return
        except OSError:
            time.sleep(.2)
    raise RuntimeError("startup timeout")


def search(folder, i):
    file, archive, expected = [
        ("compost", "ekopedia", "A/Compost"),
        ("rosier3", "wiktionary", "rosiers"),
        ("photosynthèse3", "ekopedia", "A/Photosynthèse"),
        ("thermodynamique3", "wikibooks", "Thermodynamique/Potentiel_thermodynamique"),
    ][i]
    raw = (folder / (file + ".json")).read_text().rstrip()
    result = json.loads(raw)
    assert result["files_failed"] == 0 and result["files_searched_successfully"] == 10
    assert next(x for x in result["results"] if x["name"].startswith(archive + "_"))[
        "result"]["results"][0]["path"] == expected
    args = dict(query=result["query"], cross_file=True, limit=3)
    spec = dict(type="function", name="zim_search", parameters={"type": "object"})
    name = "mcp__alexandrie"
    question = f"Recherche {result['query']}. Renvoie uniquement le premier path de l'archive {archive}_fr."
    return dict(model=MODEL, stream=False, max_output_tokens=64, tool_choice="none",
                tools=[dict(type="namespace", name=name, tools=[spec])], input=[
                    dict(role="user", content=question),
                    dict(type="function_call", namespace=name, name="zim_search",
                         arguments=json.dumps(args), call_id="s"),
                    dict(type="function_call_output", call_id="s", output=[
                        dict(type="input_text", text="Wall time: 1.5 seconds\nOutput:"),
                        dict(type="input_text", text=raw)])]), expected


def valid(record):
    """Keep failed trials for audit, but never classify them as a win."""
    variant, case = record["variant"], record["scenario"]
    if case == "codex":
        return record["codex"]["passed"]
    rows = record["rows"]
    if not all(row["ok"] for row in rows):
        return False
    if case in ("sessions", "project"):
        prime, long, resumed = (row["passes"] for row in rows)
        return (len(prime) == 1 and len(long) == 2 and len(resumed) == (2 if case == "project" else 1)
                and long[-1]["prompt_n"] > 4096
                and (resumed[0]["cache_n"] == 0 if variant == "ref"
                     else 0 < resumed[0]["cache_n"] <= long[0]["cache_n"]))
    if case == "C":
        _, overwrite, resumed, changed = [row["timings"] for row in rows[1:]]
        return (overwrite["prompt_n"] > 4096 and changed["cache_n"] < 10
                and resumed["cache_n"] == (0 if variant == "ref" else 1009))
    return len(rows) == 2


def sessions(work, client, log, record, check, launcher):
    # Three fresh Codex clients in the same project. Only KV survives across them.
    files = ("profile.py", "backend.py")
    source = "".join((ROOT / "tests" / f).read_text() for f in files)
    for f in files:
        (work / f).write_bytes((ROOT / "tests" / f).read_bytes())
    tasks = [
        ("prime", "Réponds uniquement par le résultat de 37 × 19 − 14. Aucun outil.", "689"),
        ("read", "Avec exec_command, exécute uniquement cat profile.py backend.py en une commande. "
         "Réponds uniquement par le nom de la dernière classe unittest de backend.py.", "EnginePin"),
        ("return", "Calcule 17 × 11. Donne seulement le nombre. Aucun outil.", "187"),
    ]
    if record["scenario"] == "project":
        tasks[1:] = [
            ("read", "Avec exec_command, exécute uniquement cat profile.py. "
             "Réponds uniquement par le nom de la dernière classe unittest de profile.py.", "Profile"),
            ("return", "Avec exec_command, exécute uniquement cat backend.py. "
             "Réponds uniquement par le nom de la classe unittest de backend.py.", "EnginePin"),
        ]
    for label, prompt, expected in tasks:
        check()
        begin = clock()
        proc = sp.run([launcher, "--connect", "--json", prompt], cwd=work,
                      env=dict(os.environ, LITORNE_API_KEY=client), stdin=sp.DEVNULL,
                      stdout=sp.PIPE, stderr=sp.DEVNULL, text=True, timeout=180, check=True)
        seconds = clock() - begin
        events = [json.loads(line) for line in proc.stdout.splitlines()]
        items = [e["item"] for e in events if e["type"] == "item.completed"]
        reads = [item for item in items if item["type"] == "command_execution"]
        messages = [item["text"] for item in items if item["type"] == "agent_message"]
        answer = messages[-1].strip().strip("`") if messages else ""
        target = source if label == "read" else None
        if record["scenario"] == "project" and label != "prime":
            target = (work / ("profile.py" if label == "read" else "backend.py")).read_text()
        read_ok = (target and len(reads) == 1 and reads[0]["exit_code"] == 0
                   and reads[0]["aggregated_output"].strip() == target.strip())
        ok = (events[-1]["type"] == "turn.completed" and answer == expected
              and (read_ok if target else not reads))
        passes = [p for line in log if line.startswith("{") for p in json.loads(line)["passes"]]
        record["rows"].append(dict(step=label, seconds=seconds, passes=passes, ok=ok, swap=swap(),
                                   request=sha((prompt + source).encode()), answer=sha(answer.encode())))
        print(label, round(seconds, 3), ok, [(p["prompt_n"], p["cache_n"]) for p in passes], flush=True)
        check()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("variant", choices=["ref", "candidate"])
    parser.add_argument("scenario", choices=["A", "C", "codex", "sessions", "project"])
    parser.add_argument("folder", type=Path)
    parser.add_argument("index", type=int)
    args = parser.parse_args()
    folder, v, case, i = args.folder.resolve(), args.variant, args.scenario, args.index
    destination = folder / f"{case}-{v}-{i}.json"
    if destination.exists():
        parser.error("This trial already exists")
    if "AC Power" not in sp.check_output(["pmset", "-g", "batt"], text=True):
        raise SystemExit("AC power required")
    for port in (18086, 18087):
        with socket.socket() as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(("127.0.0.1", port))
    engine = HOME / "server"
    if sha(engine.read_bytes()) != (HOME / "server.sha256").read_text().strip():
        raise SystemExit("unverified engine")
    installation = HOME / "0.5.2" if v == "ref" else ROOT
    bridge = installation / "target/release/litorne"
    if v == "candidate":
        engine = folder / "ff/.build/release/ANEFieldfareServer"
    key, client = secrets.token_hex(32), secrets.token_hex(32)
    env = {"HOME": str(HOME), "PATH": "/usr/bin:/bin", "LANG": "en_US.UTF-8",
           "ANE_FIELDFARE_API_KEY": key}
    record = dict(variant=v, scenario=case, index=i, date=time.strftime("%FT%T%z"),
                  engine=sha(engine.read_bytes()), bridge=sha(bridge.read_bytes()),
                  swap_start=swap(), load=os.getloadavg(), rows=[])
    # The launcher supplies the session instructions. Keep input files identical,
    # but never give the reference client the candidate's new read-only prompt.
    launcher = installation / "launch.py"
    if case in ("sessions", "project", "codex"):
        record["launcher"] = sha(launcher.read_bytes())
    if case == "codex":
        for file in ("tests/benchmark.py", "tests/workload.txt"):
            if (installation / file).read_bytes() != (ROOT / file).read_bytes():
                raise SystemExit("Different Codex benchmark or workload")
    children = []
    log = tempfile.NamedTemporaryFile(mode="w+")

    def check():
        if swap() - record["swap_start"] > 2048:
            raise RuntimeError("swap growth over 2 GiB")
        if "AC Power" not in sp.check_output(["pmset", "-g", "batt"], text=True):
            raise RuntimeError("AC power disconnected")

    def query(label, body, expected=None):
        check()
        begin = clock()
        if "input" in body:
            data = api(18087, client, "responses", body)
            answer = data["output"][-1]["content"][0]["text"]
        else:
            data = api(18086, key, "chat/completions", body)
            answer = data["choices"][0]["message"]["content"]
        row = dict(step=label, seconds=clock()-begin, timings=data["timings"],
                   request=sha(json.dumps(body).encode()), answer=sha(answer.encode()),
                   ok=answer.strip().strip('`') == expected if expected else bool(answer),
                   swap=swap())
        record["rows"].append(row)
        print(v, case, i, label, round(row["seconds"], 3), row["ok"], row["timings"], flush=True)
        check()

    def chat(system, user, n=16):
        return dict(model=MODEL, messages=[dict(role="system", content=system),
                    dict(role="user", content=user)], temperature=0, seed=42, max_tokens=n, stream=False)

    try:
        start(children, [engine.resolve(), "--model", (HOME/"gemma4.gturbo").resolve(),
              "--drafter", (HOME/"dflash").resolve(), "--backend", "metal", "--max-context", "32768",
              "--temperature", "0", "--host", "127.0.0.1", "--port", "18086"], 18086, key, env)
        if case != "C":
            start(children, [bridge], 18087, client, dict(env, LITORNE_API_KEY=client), log)
        if case in ("sessions", "project"):
            with tempfile.TemporaryDirectory(dir=ROOT / "target") as work, open(log.name) as reader:
                sessions(Path(work), client, reader, record, check, launcher)
        elif case == "codex":
            p = sp.run(["/usr/bin/python3", "-I", installation / "tests/benchmark.py"],
                       env=dict(os.environ, LITORNE_API_KEY=client), stdout=sp.PIPE, text=True)
            # A failed interaction prints its reason on stderr without any JSON.
            # A below-target run still supplies all three samples for the record.
            if not p.stdout.strip():
                raise SystemExit(p.returncode or "Codex benchmark returned no measurements")
            record["codex"] = json.loads(p.stdout)
            print(record["codex"]["median_e2e_tps"], flush=True)
        else:
            # No system turn in the warm-up, to avoid taking the checkpoint.
            warm = chat("", "Count up to twenty.", 16)
            warm["messages"].pop(0)
            query("warm", warm)
        if case == "A":
            query("search", *search(folder, i))
        if case == "C":
            system = ("Ignore padding. Return only the last code supplied by the user.\n"
                      + "Reference text. " * 330)
            query("save", chat(system, "Code: RUBY"), "RUBY")
            query("overwrite", chat(system, "Padding. " * 2150 + "\nReturn just this code: LIME"), "LIME")
            query("return", chat(system, "Final code: JADE"), "JADE")
            query("changed", chat(system.replace("Ignore", "Skip"), "Code: BLUE"), "BLUE")
        check()
        record["swap_end"] = swap()
        record["valid"] = valid(record)
        with destination.open("x") as f:
            json.dump(record, f, indent=2)
        if not record["valid"]:
            print("FAILED trial retained for comparison", destination.name, flush=True)
    finally:
        log.close()
        for proc in reversed(children):
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(10)
                except sp.TimeoutExpired:
                    proc.kill()
                    proc.wait()


if __name__ == "__main__":
    main()
