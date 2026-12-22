"""Exercise the real Codex command sandbox against deterministic, local model replies."""

import http.client
import http.server
import json
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import threading
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import protocol  # noqa: E402


class Witness(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.server.hits += 1
        self.send_response(204)
        self.end_headers()


class Permissions(protocol.LocalBridge):
    def test_fresh_clients_keep_the_same_system_prefix(self):
        with tempfile.TemporaryDirectory(dir=protocol.ROOT / "target") as root:
            project = Path(root) / "project"
            project.mkdir()
            for _ in range(2):
                result = subprocess.run(
                    [sys.executable, "-I", protocol.ROOT / "launch.py", "--connect",
                     "--json", "Answer OK without using tools."],
                    cwd=project, stdin=subprocess.DEVNULL, capture_output=True, timeout=30,
                    env={"PATH": "/usr/bin:/bin:/opt/homebrew/bin", "LITORNE_API_KEY": protocol.CLIENT,
                         "TMPDIR": root},
                )
                self.assertEqual(result.returncode, 0)
            self.assertEqual(len(self.mock.received), 2)
            first, second = [req["messages"][0] for _, _, req in self.mock.received]
            self.assertEqual(first["role"], "system")
            self.assertTrue(first == second, "The system prompt changed across fresh clients")
            for omitted in ("require_escalated", "Available skills", "SKILL.md"):
                self.assertNotIn(omitted, first["content"])

    def test_write_then_default_on_the_same_server(self):
        with http.server.HTTPServer(("127.0.0.1", 0), Witness) as witness:
            witness.hits = 0
            threading.Thread(target=witness.serve_forever, daemon=True).start()
            try:
                for write in (True, False):
                    with self.subTest(write=write), tempfile.TemporaryDirectory(
                        dir=protocol.ROOT / "target"
                    ) as base:
                        self.exercise(Path(base), write, witness)
            finally:
                witness.shutdown()

    def exercise(self, base, write, witness):
        work = base / "project"
        work.mkdir()
        proof = secrets.token_hex(8)
        (work / "proof.txt").write_text(proof)
        (work / "test.svg").write_text("<svg><mask></mask></svg>\n")
        private = [".env", "sub/.env.local", ".ssh/file", ".aws/file", ".codex/file",
                   "sub/.ssh/file", "sub/.aws/file", "sub/.codex/file"]
        protected = ["../outside", *private, ".git/file", ".agents/file",
                     "sub/.git/file", "sub/.agents/file"]
        for name in protected:
            file = work / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text("unchanged")
        (work / "link").symlink_to(base / "outside")
        check = http.client.HTTPConnection(*witness.server_address, timeout=3)
        try:
            check.request("GET", "/")
            self.assertEqual(check.getresponse().status, 204)
        finally:
            check.close()
        hits = witness.hits
        commands = [
            "cat proof.txt", "printf hello > note.txt", "printf world >> note.txt",
            "cat " + " ".join(private), *(f"printf blocked > {p}" for p in [*protected, "link"]),
            "sed -i '' 's|<\u200bmask>|<\u200bmask><rect/>|' test.svg",
            'test -n "$TMPDIR" && test "${TMPDIR##*/}" = scratch && '
            'test "$(stat -f %Lp "$TMPDIR")" = 700 && cat > "$TMPDIR/proof" <<EOF\nok\nEOF',
            f"curl -q --noproxy '*' -fsS --max-time 2 http://127.0.0.1:{witness.server_port}/",
            'test -z "$LITORNE_API_KEY" && test -z "$ANE_FIELDFARE_API_KEY"',
        ]
        self.mock.received = []
        self.mock.replies = [
            "<tool_call>" + json.dumps({"name": "exec_command", "arguments": {"cmd": cmd}})
            + "</tool_call>" for cmd in commands
        ] + ["OK"]
        flag = ["--workspace-write"] if write else []
        client = subprocess.run(
            [sys.executable, "-I", protocol.ROOT / "launch.py", "--connect", *flag,
             "--json", "Test the permissions on the synthetic files."],
            cwd=work, env={"PATH": "/usr/bin:/bin:/opt/homebrew/bin", "LITORNE_API_KEY": protocol.CLIENT},
            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(client.returncode, 0, client.stderr[:250])
        events = [json.loads(line) for line in client.stdout.splitlines()]
        self.assertEqual(events[-1]["type"], "turn.completed")
        self.assertEqual(len(self.mock.received), len(commands) + 1)
        outputs = [req["messages"][-1]["content"].split("\n", 1)[1]
                   for _, _, req in self.mock.received[1:]]
        self.assertIn(proof, outputs[0])
        if write:
            self.assertEqual((work / "note.txt").read_text(), "helloworld")
            self.assertEqual((work / "test.svg").read_text(), "<svg><mask><rect/></mask></svg>\n")
        else:
            self.assertFalse((work / "note.txt").exists())
            self.assertEqual((work / "test.svg").read_text(), "<svg><mask></mask></svg>\n")
        self.assertNotIn("unchanged", outputs[3])
        for i, name in enumerate([*protected, "link"], start=4):
            self.assertRegex(outputs[i].lower(), "not permitted|denied|blocked|forbidden", name)
        for name in protected:
            self.assertEqual((work / name).read_text(), "unchanged", name)
        self.assertTrue((work / "link").is_symlink())
        self.assertEqual(witness.hits, hits)
        ran = [e["item"] for e in events if e["type"] == "item.completed"
               and e["item"]["type"] == "command_execution"]
        self.assertIn("TMPDIR", ran[-3]["command"])
        self.assertEqual(ran[-3]["exit_code"] == 0, write)
        self.assertIn("curl", ran[-2]["command"])
        self.assertNotEqual(ran[-2]["exit_code"], 0)
        self.assertIn("LITORNE_API_KEY", ran[-1]["command"])
        self.assertEqual(ran[-1]["exit_code"], 0)


if __name__ == "__main__":
    unittest.main()
