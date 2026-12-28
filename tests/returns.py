"""Synthetic tests for the optional static check after declaration repair."""
import ast
import hashlib
import io
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
import launch
import python_repair
import repair as fixture
import python_returns


MAP = """def summarize(steps, labels):
    log = []
    for step in steps:
        values = {k: 0 for k in labels}
        for entry in step:
            values[entry] += 1
        snapshot = [values[k] for k in labels]
        log.append(snapshot)
    return {"changes": log}
"""
OBJECTS = 'Écris summarize(steps, labels). Retourne {"changes": liste de dictionnaires}.'
TALLY = """def track(batches, tags):
    result = []
    for group in batches:
        row = [0] * len(tags)
        for pos, tag in enumerate(tags):
            for entry in group:
                if entry == tag:
                    row[pos] += 1
        result.append(row)
    return {"totals": result}
"""
COUNTS = ('Implémente track(batches, tags). Retourne {"totals": nombre total par étiquette '
          "dans l’ordre de `tags`}.")
FENCE = fixture.FENCE


class Returns(unittest.TestCase):
    def apply(self, ticket, code, reason):
        raw = fixture.draft(code, ticket)
        with patch.object(python_repair, "HTTPConnection") as conn:
            out = python_repair.process(raw, "key", "model", fixture.PROMPT, return_check=python_returns.repair)
            conn.assert_not_called()
        src, result = fixture.events(raw), fixture.events(out)
        self.assertEqual(result[:-2], src[:-2])
        self.assertEqual(result[-1]["usage"], src[-1]["usage"])
        meta = result[-1]["litorne_returns"]
        self.assertEqual(meta["before_sha256"], hashlib.sha256(src[-2]["item"]["text"].encode()).hexdigest())
        self.assertEqual(meta["status"], "applied" if reason else "unchanged")
        self.assertEqual(meta.get("reason"), reason)
        self.assertGreaterEqual(meta["elapsed_ms"], 0)
        if not reason:
            self.assertEqual(result[-2], src[-2])
        text = result[-2]["item"]["text"]
        self.assertTrue(text.startswith(FENCE + "python\n") and text.endswith("\n" + FENCE))
        source = text.split("\n", 1)[1].rsplit("\n", 1)[0]
        ast.parse(source, feature_version=9)
        return source

    def test_dictionary_projection_retains_keys_and_other_statements(self):
        want = MAP.replace("[values[k] for k in labels]", "{k: values[k] for k in labels}")
        self.assertEqual(self.apply(OBJECTS, MAP, "objects"), want)
        self.apply(OBJECTS, want, None)
        direct = MAP.replace("snapshot = [values[k] for k in labels]\n        log.append(snapshot)",
                             "log.append([values[k] for k in labels])")
        ticket = ('Write summarize(steps, labels). Return {"changes": list of objects}.')
        self.assertIn("log.append({k: values[k] for k in labels})", self.apply(ticket, direct, "objects"))

    def test_explicit_element_description_multiple_return_sites(self):
        ticket = ('Écris summarize(steps, labels). Retourne {"n": taille, "changes": liste des relevés}, '
                  'un relevé étant un objet dont les clés sont les identifiants.')
        data = MAP.replace('    return', '        if step is None:\n            return {"n": 0, "changes": log}\n    return')
        self.assertIn("{k: values[k]", self.apply(ticket, data, "objects"))

    def test_count_total_has_one_vector_even_when_no_group_is_present(self):
        updated = self.apply(COUNTS, TALLY, "counts")
        self.assertIn("    result = [0] * len(tags)\n    for group", updated)
        self.assertIn("        row = result\n", updated)
        self.assertNotIn(".append(", updated)
        self.assertIn("row[pos] += 1", updated)
        self.apply(COUNTS, updated, None)

    def test_range_counts_and_utf8_offsets(self):
        source = TALLY.replace("pos, tag in enumerate(tags)", "pos in range(len(tags))")
        source = source.replace("entry == tag:", "entry == tags[pos]:")
        ticket = "Write track(batches, tags). Return {\"totals\": counts per label in tags order}."
        self.assertIn("row = result", self.apply(ticket, source, "counts"))
        projected = MAP.replace("snapshot", "résumé")
        self.assertIn("résumé = {k: values[k]", self.apply(OBJECTS, projected, "objects"))

    def test_do_not_move_counts_across_mutation_or_rebinding(self):
        for stmt in ("tags.clear()", "tags[0] = tag", "change(tags)", "tags_copy = tags",
                     "pos = 0", "del pos", "import math as tags", "import math as result"):
            with self.subTest(stmt=stmt):
                source = TALLY.replace("for entry in group:", stmt + "\n            for entry in group:")
                self.apply(COUNTS, source, None)
        self.apply(COUNTS.replace("track(", "len("), TALLY.replace("track(", "len("), None)
        self.apply(COUNTS, TALLY.replace("pos, tag in", "pos, pos in"), None)
        self.apply(COUNTS, TALLY.replace("result = []", "result = []\n    if not batches:\n        return {\"totals\": result}"), None)

    def test_ambiguous_matrix_or_implicit_object_keys(self):
        for desc in ("nombre par lot par étiquette dans l'ordre de tags",
                     "counts per batch per tag in tags order",
                     "nombre dans chaque groupe par étiquette dans l'ordre de tags"):
            self.apply('Écris track(batches, tags). Retourne {"totals": ' + desc + '}.', TALLY, None)
        self.apply(OBJECTS, MAP.replace("{k: 0 for k in labels}", "[0] * len(labels)"), None)

    def test_no_shape_inference_from_ambiguous_or_mismatched_prompts(self):
        for ticket in (OBJECTS.replace("liste de dictionnaires", "liste de listes"),
                       OBJECTS.replace("changes", "other"), OBJECTS.replace("steps", "values"),
                       OBJECTS.replace("summarize", "another").replace("Écris", "Demande"),
                       OBJECTS + ' Retourne {"changes": liste de listes}.',
                       OBJECTS.replace("liste de dictionnaires", "liste de dictionnaires ou de listes"),
                       OBJECTS.replace("Retourne", "Ne retourne pas"), "x" * 32769 + OBJECTS):
            with self.subTest(ticket=ticket[:80]):
                self.apply(ticket, MAP, None)
        for description in ("matrice des nombres par requête", "entiers", "un nombre par lot et par étiquette",
                            "nombre par lot dans l'ordre de batches", "nombres par clé dans l'ordre de clefs"):
            self.apply('Écris track(batches, tags). Retourne {"totals": ' + description + '}.', TALLY, None)

    def test_unsafe_aliases_and_side_effects_are_left_alone(self):
        for code in (MAP.replace("values[k]", "f(values[k])"),
                     MAP.replace("for k in labels]", "for k in labels if k]"),
                     MAP.replace("log.append(snapshot)", "use(snapshot)\n        log.append(snapshot)"),
                     MAP.replace("    return", "    use(log)\n    return"),
                     MAP.replace("    return", '    if not labels:\n        return {"changes": []}\n    return'),
                     MAP.replace("    return", "    log.clear()\n    return"),
                     MAP.replace("    log =", "    other = log ="),
                     MAP.replace("    log =", "    global log\n    log ="),
                     MAP.replace("    log =", "    if False:\n        log ="),
                     MAP.replace("for k in labels]", "for k in keys()]"),
                     MAP.replace("log.append(snapshot)", "if step: log.append(snapshot)"),
                     MAP.replace("return {\"changes\": log}", 'return {"changes": log, "also": log}')):
            with self.subTest(code=code[:100]):
                self.apply(OBJECTS, code, None)
        for code in (TALLY.replace("+= 1", "+= weight"), TALLY.replace("enumerate(tags)", "enumerate(batches)"),
                     TALLY.replace("result.append(row)", "use(row)\n        result.append(row)"),
                     TALLY.replace("result.append(row)", "if group: continue\n        result.append(row)"),
                     TALLY.replace("result.append(row)", "result.append(row); other()"),
                     TALLY.replace("    return", "    use(result)\n    return"),
                     TALLY.replace("    result =", "    len = other\n    result ="),
                     TALLY.replace("    result =", "    tags = []\n    result =")):
            with self.subTest(code=code[:100]):
                self.apply(COUNTS, code, None)

    def test_eligibility_and_fallback_preserve_d2(self):
        raw = fixture.draft(MAP.replace("def summarize", "def other"), OBJECTS)
        baseline = fixture.events(python_repair.process(raw, "key", "model", fixture.PROMPT))
        self.assertNotIn("litorne_returns", baseline[-1])
        for check in (python_returns.repair, Mock(side_effect=ValueError("declined"))):
            result = fixture.events(python_repair.process(raw, "key", "model", fixture.PROMPT, return_check=check))
            self.assertEqual(result[-1]["litorne_repair"]["status"], "applied")
            self.assertIn("def summarize", result[-2]["item"]["text"])
            meta = result[-1]["litorne_returns"]
            self.assertEqual(meta["before_sha256"], hashlib.sha256(baseline[-2]["item"]["text"].encode()).hexdigest())
            if check is python_returns.repair:
                self.assertEqual(meta["status"], "applied")
            else:
                self.assertEqual(meta["status"], "error")
                self.assertEqual(result[-2], baseline[-2])
        for data in (raw.replace(b"cat request.md", b"cat other.md"), raw.replace(b"turn.completed", b"turn.failed"),
                     fixture.draft(MAP, OBJECTS, exit_code=1)):
            check = Mock()
            self.assertEqual(python_repair.process(data, "key", "model", fixture.PROMPT, return_check=check), data)
            check.assert_not_called()

    def test_launcher_requires_declaration_repair_and_read_only_mode(self):
        for opts in ([], ["--json"], ["--json", "--repair-python", "--workspace-write"],
                     ["--json", "--repair-python", "--thinking"], ["--json", "--repair-python", "--mcp-config", "bad"]):
            result = subprocess.run([sys.executable, "-I", ROOT / "launch.py", "--connect", "--repair-returns",
                                     *opts, fixture.PROMPT], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("requires", result.stderr)
            self.assertNotIn("unrecognized arguments", result.stderr)

    def test_csv_benchmark_never_activates_or_buffers_the_python_checks(self):
        import benchmark
        for options in (["--repair-python"], ["--repair-python", "--repair-returns"]):
            client = Mock(returncode=0)
            client.wait.return_value = 0
            args = ["launch.py", "--connect", "--json", *options, benchmark.TASK]
            with patch.object(sys, "argv", args), patch.object(launch, "CODEX", Path(sys.executable)), \
                    patch.object(launch, "ready"), patch.dict(launch.os.environ, {launch.API_KEY: "k" * 64}), \
                    patch.object(launch.os, "umask"), patch.object(launch.resource, "setrlimit"), \
                    patch.object(launch.signal, "signal"), patch.object(launch, "cli", return_value=client) as cli, \
                    patch.object(python_repair, "process") as check:
                self.assertEqual(launch.main(), 0)
                self.assertFalse(cli.call_args.kwargs["capture"])
                self.assertEqual(cli.call_args.args[2], benchmark.TASK)
                client.communicate.assert_not_called()
                check.assert_not_called()

    def test_launcher_applies_both_checks_only_on_request(self):
        raw = fixture.draft(MAP.replace("def summarize", "def other"), OBJECTS)
        for opts in ([], ["--repair-returns"]):
            output = io.BytesIO()
            stdout = io.TextIOWrapper(output, encoding="utf-8")
            client = Mock(returncode=0)
            client.communicate.return_value = (raw, None)
            args = ["launch.py", "--repair-python", "--json", "--connect", *opts, fixture.PROMPT]
            with patch.object(sys, "argv", args), patch.object(sys, "stdout", stdout), \
                    patch.object(launch, "CODEX", Path(sys.executable)), patch.object(launch, "ready"), \
                    patch.dict(launch.os.environ, {launch.API_KEY: "k" * 64}), patch.object(launch.os, "umask"), \
                    patch.object(launch.resource, "setrlimit"), patch.object(launch.signal, "signal"), \
                    patch.object(launch, "cli", return_value=client) as cli, patch.object(python_repair, "request") as ask:
                self.assertEqual(launch.main(), 0)
                self.assertTrue(cli.call_args.kwargs["capture"])
                ask.assert_not_called()
            result = fixture.events(output.getvalue())
            self.assertEqual(result[-1]["litorne_repair"]["status"], "applied")
            self.assertIn("def summarize", result[-2]["item"]["text"])
            self.assertEqual("litorne_returns" in result[-1], bool(opts))
            self.assertEqual("{k: values[k]" in result[-2]["item"]["text"], bool(opts))


if __name__ == "__main__":
    unittest.main()
