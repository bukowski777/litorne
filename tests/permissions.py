"""Exercise the real Codex command sandbox against deterministic, local model replies."""

import http.client
import http.server
import json
from pathlib import Path
import secrets
import shlex
import subprocess
import sys
import tempfile
import threading
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mcp_server  # noqa: E402
import protocol  # noqa: E402


class Witness(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.server.hits += 1
        self.send_response(204)
        self.end_headers()


class Permissions(protocol.LocalBridge):
    def test_http_mcp_token_stays_out_of_shell_and_model(self):
        token = secrets.token_hex(16)

        class Server(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                if self.headers.get("Authorization") != "Bearer " + token:
                    self.send_error(403)
                    return
                message = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                data = json.dumps(mcp_server.reply(message)).encode() if "id" in message else b""
                self.send_response(200 if data else 202)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Server) as httpd, \
                tempfile.TemporaryDirectory(dir=protocol.ROOT / "target") as root:
            threading.Thread(target=httpd.serve_forever, daemon=True).start()
            config = Path(root) / "mcp.json"
            config.write_text(json.dumps({"mcp_servers": {"math": {
                "url": f"http://127.0.0.1:{httpd.server_port}/mcp", "required": True,
                "bearer_token_env_var": "LITORNE_MCP_TOKEN", "enabled_tools": ["double"]}}}))
            self.mock.replies = ['<tool_call>{"name":"mcp__math.double","arguments":{"n":3}}</tool_call>',
                                 '<tool_call>\ntest -z "$LITORNE_MCP_TOKEN" && echo clean\n</tool_call>', "OK"]
            try:
                result = subprocess.run(
                    [sys.executable, "-I", protocol.ROOT / "launch.py", "--connect", "--mcp-config",
                     config, "--json", "Test."], cwd=root, stdin=subprocess.DEVNULL,
                    capture_output=True, timeout=30, env={"PATH": "/usr/bin:/bin:/opt/homebrew/bin",
                                                          "LITORNE_API_KEY": protocol.CLIENT,
                                                          "LITORNE_MCP_TOKEN": token})
                self.assertFalse(token.encode() in result.stdout + result.stderr)
                self.assertFalse(token in str(self.mock.received))
                self.assertEqual(result.returncode, 0)
                messages = self.mock.received[-1][2]["messages"]
                self.assertIn("double=6", messages[-3]["content"])
                self.assertIn("clean", messages[-1]["content"])
            finally:
                httpd.shutdown()

    def test_mcp_clients(self):
        with tempfile.TemporaryDirectory(dir=protocol.ROOT / "target") as root:
            config = Path(root) / "mcp file.json"
            server = {"command": sys.executable, "args": ["-I", str(protocol.ROOT / "tests/mcp_server.py")],
                      "enabled_tools": ["double"], "required": True, "output_token_limit": 512}
            offline = {"command": "/no/such/executable", "enabled_tools": ["read"]}

            def run(servers, *flags):
                config.write_text(json.dumps({"mcp_servers": servers}))
                self.mock.received = []
                return subprocess.run(
                    [sys.executable, "-I", protocol.ROOT / "launch.py", "--connect",
                     "--json", "--mcp-config", config, *flags, "Double 7."],
                    cwd=root, stdin=subprocess.DEVNULL, capture_output=True, timeout=30,
                    env={"PATH": "/usr/bin:/bin:/opt/homebrew/bin", "LITORNE_API_KEY": protocol.CLIENT})

            failure = run({"docs": dict(offline, required=True)})
            self.assertNotEqual(failure.returncode, 0)
            self.assertFalse(self.mock.received)
            self.mock.replies = ['<tool_call>{"name":"mcp__math.double","arguments":{"n":7}}</tool_call>', "OK"]
            for flags in [[], ["--thinking"], *[["--thinking-budget", str(n)]
                                               for n in (512, 1024, 2048)], ["--workspace-write"]]:
                self.mock.reasoning = 2 if any(flag.startswith("--thinking") for flag in flags) else None
                self.mock.forced = False if "--thinking-budget" in flags else None
                result = run({"math": server, "offline": offline}, *flags)
                self.assertEqual(result.returncode, 0, result.stderr[:300])
                messages = self.mock.received[-1][2]["messages"]
                self.assertIn("double=14", messages[-1]["content"])
                self.assertNotIn("mcp__math.hidden", messages[0]["content"])
            self.mock.replies = ["OK"]
            self.assertEqual(run({}).returncode, 0)
            self.assertNotIn("mcp__math", self.mock.received[0][2]["messages"][0]["content"])

    def test_alexandrie_only_on_the_requesting_client(self):
        with tempfile.TemporaryDirectory(dir=protocol.ROOT / "target") as root:
            config = Path(root) / ".config/litorne/mcp.json"
            config.parent.mkdir(parents=True, mode=0o700)
            project = Path(root) / "project"
            project.mkdir()
            # The trusted launcher, like the real library, supplies its own sandbox.
            launcher = Path(root) / "library"
            marker = project / "server-write"
            check = ("import os,runpy,sys\n"
                     "assert os.getcwd() == '/' and 'LITORNE_API_KEY' not in os.environ\n"
                     "try: open(sys.argv[1], 'x').close()\n"
                     "except PermissionError: pass\n"
                     "else: sys.exit(1)\n"
                     "runpy.run_path(sys.argv[2], run_name='__main__')")
            command = ["/usr/bin/sandbox-exec", "-p", "(version 1)(allow default)(deny file-write*)(deny network*)",
                       sys.executable, "-I", "-B", "-c", check, str(marker), str(protocol.ROOT / "tests/mcp_server.py")]
            launcher.write_text("#!/bin/sh\nexec " + shlex.join(command) + "\n")
            launcher.chmod(0o700)
            server = {"command": str(launcher), "enabled_tools": ["zim_search", "zim_health"]}
            config.write_text(json.dumps({"mcp_servers": {
                "alexandrie": server, "not_requested": {"command": "/missing", "required": True}
            }}))
            config.chmod(0o600)

            def client(*flags):
                self.mock.received = []
                # Substitute only the account lookup. Never access a personal MCP profile.
                bootstrap = ("import sys; sys.path.insert(0,sys.argv.pop(1)); import launch; "
                             "launch.account_home = launch.Path.home; sys.exit(launch.main())")
                result = subprocess.run(
                    [sys.executable, "-I", "-c", bootstrap, str(protocol.ROOT), "--connect", "--json",
                     *flags, "Search the library for Atlas."], cwd=project, stdin=subprocess.DEVNULL,
                    capture_output=True, timeout=30, env={"HOME": root, "PATH": "/usr/bin:/bin:/opt/homebrew/bin",
                                                         "LITORNE_API_KEY": protocol.CLIENT})
                self.assertEqual(result.returncode, 0, result.stderr[:300])
                events = [json.loads(line) for line in result.stdout.splitlines()]
                return [(e["item"]["server"], e["item"]["tool"], e["item"]["status"]) for e in events
                        if e["type"] == "item.completed" and e["item"]["type"] == "mcp_tool_call"]

            self.mock.replies = ['<tool_call>{"name":"mcp__alexandrie.zim_health","arguments":{}}</tool_call>',
                                 '<tool_call>{"name":"mcp__alexandrie.zim_search","arguments":{"query":"Atlas"}}</tool_call>',
                                 "OK"]
            for mode in ([], ["--workspace-write"]):
                self.assertEqual(client("--alexandrie", *mode), [("alexandrie", "zim_health", "completed"),
                                                                 ("alexandrie", "zim_search", "completed")])
                self.assertFalse(marker.exists())
                messages = self.mock.received[-1][2]["messages"]
                self.assertIn("fixture-library-ready", str(messages))
                self.assertIn("fixture.zim A/Atlas", messages[-1]["content"])
                self.assertNotIn("mcp__alexandrie.double", messages[0]["content"])
            self.mock.replies = ["OK"]
            self.assertEqual(client(), [])
            self.assertNotIn("mcp__alexandrie", self.mock.received[0][2]["messages"][0]["content"])

    def test_project_instructions_reach_the_model(self):
        with tempfile.TemporaryDirectory(dir=protocol.ROOT / "target") as root:
            rule = "Rule " + secrets.token_hex(8)
            (Path(root) / "AGENTS.md").write_text(rule)
            result = subprocess.run(
                [sys.executable, "-I", protocol.ROOT / "launch.py", "--connect", "--json", "Answer OK."],
                cwd=root, stdin=subprocess.DEVNULL, capture_output=True, timeout=30,
                env={"PATH": "/usr/bin:/bin:/opt/homebrew/bin", "LITORNE_API_KEY": protocol.CLIENT},
            )
            self.assertEqual(result.returncode, 0)
            self.assertIn(rule, str(self.mock.received[0][2]["messages"]))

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
            for omitted in ("require_escalated", "Available skills", "SKILL.md",
                            "<permissions instructions>", "<environment_context>"):
                self.assertNotIn(omitted, str(self.mock.received[0][2]["messages"]))
            self.assertIn(json.dumps(str(project.resolve()), ensure_ascii=False), first["content"])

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
        for _, _, request in self.mock.received:
            rules = request["messages"][0]["content"]
            self.assertEqual("tee notes.txt" in rules, write)
            self.assertEqual("run ls and read" in rules, write)
        outputs = [req["messages"][-1]["content"].split("\n", 1)[1]
                   for _, _, req in self.mock.received[1:]]
        self.assertIn(proof, outputs[0])
        self.assertEqual("```text" in outputs[0], not write)
        self.assertEqual("Process exited with code 0" in outputs[0], write)
        if not write:
            self.assertNotIn("```text", outputs[1])  # Denied write.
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
