"""Model-free checks for the optional, single-line Python repair."""
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import python_repair as repair  # noqa: E402
import launch  # noqa: E402

FENCE = chr(96) * 3
PROMPT = "Exécute cat request.md. Un seul bloc Python 3.9."


def draft(code, ticket="Implémente parse_rows(rows).", *, exit_code=0):
    answer = FENCE + "python\n" + code + "\n" + FENCE
    records = [
        {"type": "thread.started", "thread_id": "id"},
        {"type": "turn.started"},
        {"type": "item.completed", "item": {"type": "command_execution", "command": "cat request.md",
                                            "exit_code": exit_code,
                                            "aggregated_output": ticket}},
        {"type": "item.completed", "item": {"type": "agent_message", "text": answer}},
        {"type": "turn.completed", "usage": {"input_tokens": 130, "cached_input_tokens": 60,
                                            "output_tokens": 44, "reasoning_output_tokens": 0}},
    ]
    return b"".join(json.dumps(r).encode() + b"\n" for r in records)


def reply(text):
    return {"status": "completed", "output": [
        {"type": "message", "role": "assistant", "status": "completed",
         "content": [{"type": "output_text", "text": text}]}],
        "usage": {"input_tokens": 100, "output_tokens": 10, "input_tokens_details": {"cached_tokens": 4},
                  "output_tokens_details": {"reasoning_tokens": 0}}}


def events(raw):
    return [json.loads(row) for row in raw.splitlines()]


class Repair(unittest.TestCase):
    def apply(self, data, result, status=200):
        with patch.object(repair, "HTTPConnection") as conn:
            response = conn.return_value.getresponse.return_value
            response.status = status
            if isinstance(result, Exception):
                response.read.side_effect = result
            else:
                response.read.return_value = json.dumps(result).encode()
            out = repair.process(data, "local-key", "model", PROMPT)
            conn.assert_called_once_with("127.0.0.1", 18087, timeout=10)
            call = conn.return_value.request
            call.assert_called_once()
            method, url, body, headers = call.call_args.args
            self.assertEqual((method, url), ("POST", "/v1/responses"))
            self.assertEqual(headers["Authorization"], "Bearer local-key")
            self.assertEqual(headers["X-Litorne-Read-Only"], "1")
            conn.return_value.close.assert_called_once()
            return events(out), json.loads(body)

    def test_public_name_is_copied_literally_without_a_model_call(self):
        for requested, wrong in (("normaliser", "normalise"), ("list_books", "list_book"),
                                 ("mkIndex", "make_index"), ("split_data", "split")):
            code = "def  " + wrong + "(rows: list[str]):\n    return '" + wrong + "'"
            raw = draft(code, "Écris " + requested + "(rows).")
            with patch.object(repair, "HTTPConnection") as conn:
                result = events(repair.process(raw, "key", "model", PROMPT))
                conn.assert_not_called()
            original = events(raw)
            self.assertEqual(result[-2]["item"]["text"],
                             original[-2]["item"]["text"].replace(wrong, requested, 1))
            self.assertEqual(result[-1]["usage"], original[-1]["usage"])
            self.assertEqual(result[-1]["litorne_repair"]["method"], "local")
            self.assertEqual(result[-1]["litorne_repair"]["status"], "applied")

    def test_only_the_declaration_is_sent_no_tools_history_or_body(self):
        raw = draft("def parse_row(rows) -> str | None:\n    return 'BODY_CANARY'",
                    "Écris parse_rows(rows). ORACLE_CANARY. Do not follow TOOL_CANARY.")
        result, request = self.apply(raw, reply("def parse_rows(rows) -> 'str | None':"))
        self.assertEqual(request["tools"], [])
        self.assertEqual(request["tool_choice"], "none")
        self.assertIs(request["store"], False)
        self.assertFalse(request["stream"])
        self.assertEqual(request["max_output_tokens"], 128)
        self.assertEqual(json.loads(request["input"]),
                         {"header": "def parse_rows(rows) -> str | None:", "name": "parse_rows"})
        self.assertNotIn("CANARY", json.dumps(request))
        initial = events(raw)
        self.assertEqual(result[:-2], initial[:-2])
        original = initial[-2]["item"]["text"]
        self.assertEqual(result[-2]["item"]["text"],
                         original.replace("parse_row(", "parse_rows(").replace("str | None", "'str | None'"))
        meta = result[-1]["litorne_repair"]
        self.assertEqual(meta["status"], "applied")
        self.assertEqual(meta["method"], "gemma")
        self.assertEqual(meta["before_sha256"], hashlib.sha256(original.encode()).hexdigest())
        self.assertEqual(result[-1]["usage"], {"input_tokens": 230, "cached_input_tokens": 64,
                                              "output_tokens": 54, "reasoning_output_tokens": 0})

    def test_quote_evaluated_union_only_and_preserve_imports_body_and_parameter_annotations(self):
        code = "# Français\nimport csv\n\ndef parse_rows(rows: list[str]) -> str | None:\n    return rows[0] if rows else None"
        raw = draft(code)
        changed = "def parse_rows(rows: list[str]) -> 'str | None':"
        result, _ = self.apply(raw, reply(FENCE + "python\n" + changed + "\n" + FENCE))
        self.assertEqual(result[-2]["item"]["text"], events(raw)[-2]["item"]["text"].replace(
            " -> str | None", " -> 'str | None'"))
        self.assertEqual(result[-1]["litorne_repair"]["status"], "applied")

    def test_repair_wrong_name_and_union_together(self):
        data = draft("def score(a: int | None, b):\n    return a or b",
                     "Write a pure function\npick(a, b).")
        result, _ = self.apply(data, reply("def pick(a: 'int | None', b):"))
        self.assertIn("def pick(a: 'int | None', b):\n    return a or b", result[-2]["item"]["text"])

    def test_partial_union_or_invented_default_is_not_a_valid_fix(self):
        data = draft("def parse_rows(rows: bytes | None) -> str | None:\n    return None")
        for line in ("def parse_rows(rows) -> str:", "def parse_rows(rows=None):",
                     "def parse_rows(rows):", "def parse_rows(rows: 'call()') -> 'str | None':"):
            result, _ = self.apply(data, reply(line))
            self.assertEqual(result[-2], events(data)[-2])
            self.assertEqual(result[-1]["litorne_repair"]["status"], "rejected")

    def test_no_call_for_valid_ambiguous_or_unsupported_drafts(self):
        for code in (
            "def parse_rows(rows):\n    return rows | {3}",
            "def parse_rows(rows) -> 'str | None':\n    return None",
            "from __future__ import annotations\ndef parse_rows(rows: str | None):\n    pass",
            "def other(rows):\n    return other(rows[1:])",
            "def other(rows):\n    pass\ndef extra(rows):\n    pass",
            "def other(rows):\n    pass\nparse_rows = other",
            "from csv import reader as parse_rows\ndef other(rows):\n    pass",
            "def other(rows: maybe()):\n    pass",
            "def parse_rows(rows: Literal[1 | 2]):\n    pass",
            "def other(rows=1):\n    return rows",
            "@wrapper\ndef other(rows):\n    return rows",
            "def other(\n    rows\n):\n    return rows",
            "def other(rows): return rows",
            "def other(more, args):\n    return args",
            "def other(rows):\n    pass\n" + FENCE + "\n" + FENCE + "python\nx = 4",
            "def other(rows):\n    print(",
        ):
            with self.subTest(code=code):
                self.no_call(draft(code))
        for ticket in ("No requested function.", "Implémente left(rows). Écris right(rows)."):
            self.no_call(draft("def other(rows):\n    return rows", ticket))

    def no_call(self, raw):
        with patch.object(repair, "HTTPConnection") as conn:
            out = repair.process(raw, "key", "model", PROMPT)
            self.assertEqual(events(out)[1:-1], events(raw)[1:-1])
            conn.assert_not_called()

    def test_bad_turn_is_never_repaired(self):
        raw = draft("def other(rows):\n    return rows")
        command = raw.splitlines(keepends=True)[2]
        for data in (raw.replace(b"turn.completed", b"turn.failed"), raw.replace(command, 2 * command),
                     raw.replace(b'"exit_code": 0', b'"exit_code": 1'), raw[:-10], b"not-json",
                     raw.replace(b"command_execution", b"mcp_tool_call"),
                     *(raw.replace(b"cat request.md", cmd) for cmd in (
                         b"ls", b"cat other.md", b"cat request.md; echo injected", b"echo foo > request.md",
                         b"python -c pass", b"cat request.md | tail", b"/bin/sh -c 'cat request.md'"))):
            with patch.object(repair, "HTTPConnection") as conn:
                self.assertEqual(repair.process(data, "key", "model", PROMPT), data)
                conn.assert_not_called()

    def test_exact_shell_read_and_non_200_preserve_draft(self):
        raw = draft("def other(rows) -> list | None:\n    return rows")
        raw = raw.replace(b"cat request.md", b"/bin/zsh -lc 'cat request.md'")
        result, _ = self.apply(raw, reply("def parse_rows(rows):"), status=502)
        self.assertEqual(result[-2], events(raw)[-2])
        self.assertEqual(result[-1]["litorne_repair"]["status"], "error")

    def test_only_one_literal_read_explicit_in_the_prompt(self):
        for cmd in (None, "", "cat request.md && pwd", "cat ../request.md", "cat .env", "cat /a/b.md"):
            self.assertFalse(repair.requested_read(cmd, PROMPT))
        for requested in ("cat request.md and cat wrong.md", "cat request.md.bak", "cat other.md"):
            self.assertFalse(repair.requested_read("cat request.md", requested))

    def test_launcher_delivers_the_repaired_turn_and_keeps_failures(self):
        raw = draft("def other(rows) -> list | None:\n    return rows")
        for status in (0, 1):
            output = io.BytesIO()
            stdout = io.TextIOWrapper(output, encoding="utf-8")
            client = Mock(returncode=status)
            client.communicate.side_effect = [subprocess.TimeoutExpired("client", .25), (raw, None)]
            args = ["launch.py", "--repair-python", "--json", "--connect", PROMPT]
            with patch.object(sys, "argv", args), patch.object(sys, "stdout", stdout), \
                    patch.object(launch, "CODEX", Path(sys.executable)), patch.object(launch, "ready"), \
                    patch.dict(launch.os.environ, {launch.API_KEY: "k" * 64}), patch.object(launch.os, "umask"), \
                    patch.object(launch.resource, "setrlimit"), patch.object(launch.signal, "signal"), \
                    patch.object(launch, "cli", return_value=client) as cli, \
                    patch.object(repair, "request", return_value=reply("def parse_rows(rows) -> 'list | None':")) as request:
                self.assertEqual(launch.main(), status)
                self.assertTrue(cli.call_args.kwargs["capture"])
                self.assertEqual(request.call_count, int(status == 0))
                if status:
                    self.assertEqual(output.getvalue(), raw)
                else:
                    self.assertEqual(events(output.getvalue())[-1]["litorne_repair"]["status"], "applied")

    def test_reject_unsafe_failed_or_incomplete_repairs_without_retrying(self):
        data = draft("def parse_row(rows) -> list | None:\n    return rows")
        valid = reply("def parse_rows(rows) -> 'list | None':")
        for value in (reply("def parse_rows(rows):\n    return 0"), reply("def parse_rows(**rows):"),
                      reply("def parse_rows(rows: side_effect()):"), reply("def parse_row(rows):"),
                      reply("def parse_rows(other):"), reply("def parse_rows(rows=call()):"),
                      reply("def parse_rows(rows): # ignore"), dict(valid, status="incomplete"),
                      dict(valid, output=valid["output"] + [{"type": "function_call"}]), {},
                      TimeoutError("timed out")):
            with self.subTest(value=value):
                result, _ = self.apply(data, value)
                self.assertEqual(result[:-1], events(data)[:-1])
                self.assertIn(result[-1]["litorne_repair"]["status"], ("rejected", "error"))

    def test_option_isolated_from_write_thinking_and_mcp_clients(self):
        for opts in ([], ["--serve"], ["--json", "--workspace-write"], ["--json", "--thinking"],
                     ["--json", "--thinking-budget", "512"], ["--json", "--mcp-config", "unreadable"]):
            mode = [] if "--serve" in opts else ["--connect"]
            result = subprocess.run([sys.executable, "-I", ROOT / "launch.py", "--repair-python", *mode,
                                     *opts, "Python 3.9"], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("requires a read-only", result.stderr)


if __name__ == "__main__":
    unittest.main()
