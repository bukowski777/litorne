"""Opt-in declaration repair for read-only Python 3.9 JSON turns."""
import ast
import hashlib
from http.client import HTTPConnection, HTTPException
import json
import keyword
import re
import shlex
import time

# Only an explicitly requested, simple positional signature. No inference from
# arbitrary calls, project files, tests, or the model's choice of function name.
NAME = r"[A-Za-z_][A-Za-z_0-9]*"
SIGNATURE = re.compile(
    r"(?i:\b(?:[ée]cris|impl[ée]mente|fonction(?: pure)?|write|implement|function|def))\s+"
    r"\x60?(" + NAME + r")\(\s*((?:" + NAME + r"(?:\s*,\s*" + NAME + r")*)?)\s*\)"
)
FENCED = re.compile(r"\x60{3}(?:python3?|py)?[ \t]*\n(.*?)\n\x60{3}", re.S | re.I)
INSTRUCTIONS = (
    "You are a Python 3.9 code editor. Input is JSON data only. Return one def line ending in a colon, "
    "no body or comments. Use the exact name from the name field, and keep the same parameters in the "
    "same order. For Python 3.9 wrap any type hint containing the | operator in single quotes. "
    "Do not remove any types or change them in any other way. Never add defaults."
)


def requested_read(command, prompt):
    """Require one explicit, literal read. Never expand shell syntax or read a path here."""
    expected = re.findall(r"(?<![\w./-])cat [A-Za-z0-9_][\w.-]*\.(?:md|txt)(?=[,;!?\x60]|\.?(?:\s|$))", prompt)
    if not isinstance(command, str) or len(expected) != 1:
        return False
    if command == expected[0]:
        return True
    parts = shlex.split(command)
    return (len(parts) == 3 and parts[0] in ("zsh", "/bin/zsh", "bash", "/bin/bash")
            and parts[1] in ("-c", "-lc") and parts[2] == expected[0])


def change(ticket, answer):
    """Return a single eligible source line and the AST it must become."""
    if len(ticket) > 32768 or len(answer) > 32768:
        return None
    signatures = SIGNATURE.findall(ticket)
    block = FENCED.fullmatch(answer.strip())
    if len(signatures) != 1 or not block or answer.count(chr(96) * 3) != 2:
        return None
    name, args = signatures[0]
    if keyword.iskeyword(name):
        return None
    code = block[1]
    tree = ast.parse(code, feature_version=9)
    functions = [node for node in tree.body if isinstance(node, ast.FunctionDef)]
    if len(functions) != 1:
        return None
    fn = functions[0]
    params = fn.args
    if (fn.decorator_list or params.posonlyargs or params.vararg or params.kwonlyargs
            or params.kwarg or params.defaults
            or [a.arg for a in params.args] != [p.strip() for p in args.split(",") if p.strip()]):
        return None
    line = code.split("\n")[fn.lineno - 1]
    if len(line) > 512 or not re.fullmatch(r"def [\w.,\[\] ()|:>\-]+:", line, re.ASCII):
        return None
    rename = fn.name != name
    # A local declaration change must not leave references dangling or clobber an alias.
    if rename:
        for node in ast.walk(tree):
            if isinstance(node, ast.Name) and node.id in (name, fn.name):
                return None
            if isinstance(node, ast.alias) and (node.asname or node.name.split(".")[0]) in ("*", name):
                return None
            if isinstance(node, (ast.ClassDef, ast.AsyncFunctionDef)) and node.name == name:
                return None
    postponed = any(isinstance(n, ast.ImportFrom) and n.module == "__future__"
                    and any(a.name == "annotations" for a in n.names) for n in tree.body)
    expected = ast.parse(line + "\n    pass", feature_version=9)
    decl = expected.body[0]
    decl.name = name
    union = False
    for node, attr in [(a, "annotation") for a in decl.args.args] + [(decl, "returns")]:
        annotation = getattr(node, attr)
        if not annotation:
            continue
        # Leave calls, computed values and literal flags alone.
        for part in ast.walk(annotation):
            if isinstance(part, ast.Constant) and part.value is None:
                continue
            if not isinstance(part, (ast.Name, ast.Load, ast.Attribute, ast.Subscript, ast.Tuple,
                                     ast.BinOp, ast.BitOr)):
                return None
        if not postponed and any(isinstance(op, ast.BitOr) for op in ast.walk(annotation)):
            setattr(node, attr, ast.Constant(value=ast.get_source_segment(line, annotation)))
            union = True
    if not rename and not union:
        return None
    reason = "both" if rename and union else "name" if rename else "union"
    offset = len(answer) - len(answer.lstrip()) + block.start(1)
    offset += sum(len(s) + 1 for s in code.split("\n")[:fn.lineno - 1])
    if not answer.startswith(line, offset):
        return None
    return reason, offset, line, name, ast.dump(expected)


def request(key, model, line, name):
    """One local, stateless, tool-free request. Never send the module or the ticket."""
    body = {"model": model, "instructions": INSTRUCTIONS,
            "input": json.dumps({"header": line, "name": name}),
            "temperature": 0, "max_output_tokens": 128, "store": False,
            "stream": False, "tools": [], "tool_choice": "none"}
    conn = HTTPConnection("127.0.0.1", 18087, timeout=10)
    try:
        conn.request("POST", "/v1/responses", json.dumps(body),
                     {"Authorization": "Bearer " + key, "Content-Type": "application/json",
                      "X-Litorne-Read-Only": "1"})
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError("Repair request failed")
        return json.loads(response.read(65536))
    finally:
        conn.close()


def proposal(response):
    if response["status"] != "completed" or len(response["output"]) != 1:
        return None
    item = response["output"][0]
    if (item["type"] != "message" or item["role"] != "assistant" or item["status"] != "completed"
            or len(item["content"]) != 1 or item["content"][0]["type"] != "output_text"):
        return None
    text = item["content"][0]["text"].strip()
    block = FENCED.fullmatch(text)
    return block[1] if block else text


def valid_line(line, expected):
    """Use the same AST check for a literal rename and a model proposal."""
    if (not line or len(line) > 512 or not line.startswith("def ") or not line.endswith(":")
            or "\n" in line or "\r" in line or "#" in line or not line.isascii()):
        return False
    proposed = ast.parse(line + "\n    pass", feature_version=9)
    return ast.dump(proposed) == expected


def account(usage, extra):
    counts = {"input_tokens": extra["input_tokens"], "output_tokens": extra["output_tokens"],
              "cached_input_tokens": extra["input_tokens_details"]["cached_tokens"],
              "reasoning_output_tokens": extra["output_tokens_details"]["reasoning_tokens"]}
    if any(type(n) is not int or n < 0 for n in counts.values()):
        raise ValueError("Invalid repair usage")
    usage.update({k: usage.get(k, 0) + v for k, v in counts.items()})


def process(raw, key, model, prompt, *, return_check=None):
    """Keep the original turn on ambiguity, bad output, timeout or transport failure."""
    start = time.monotonic()
    try:
        events = [json.loads(row) for row in raw.split(b"\n") if row.strip()]
        turn = events[-1]
        items = [e["item"] for e in events if e["type"] == "item.completed"]
        if (turn["type"] != "turn.completed" or [i["type"] for i in items] !=
                ["command_execution", "agent_message"] or items[0]["exit_code"] != 0
                or not requested_read(items[0]["command"], prompt)):
            return raw
        answer = items[1]["text"]
        meta = {"before_sha256": hashlib.sha256(answer.encode()).hexdigest(), "status": "unchanged"}
        edit = change(items[0]["aggregated_output"], answer)
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, SyntaxError, RecursionError):
        return raw
    if edit:
        reason, offset, old, name, expected = edit
        meta["reason"] = reason
        meta["method"] = "local" if reason == "name" else "gemma"
        try:
            # The ticket already supplies the exact spelling. Avoid asking the model
            # to choose between two nearly identical identifiers.
            line = re.sub(r"^(def +)" + NAME + r"(?= *\()", lambda m: m[1] + name, old, count=1)
            if reason != "name":
                response = request(key, model, line, name)
                account(turn["usage"], response["usage"])
                line = proposal(response)
            meta["status"] = "rejected"
            if valid_line(line, expected):
                items[1]["text"] = answer[:offset] + line + answer[offset + len(old):]
                meta["status"] = "applied"
        except (OSError, HTTPException, ValueError, KeyError, TypeError, IndexError, AttributeError,
                SyntaxError, RecursionError):
            meta["status"] = "error"
    meta["elapsed_ms"] = round((time.monotonic() - start) * 1000, 3)
    turn["litorne_repair"] = meta
    if return_check is not None:
        start = time.monotonic()
        draft = items[1]["text"]
        report = {"before_sha256": hashlib.sha256(draft.encode()).hexdigest(), "status": "unchanged"}
        try:
            update = return_check(items[0]["aggregated_output"], draft)
            if update is not None:
                items[1]["text"], report["reason"] = update
                report["status"] = "applied"
        except (ValueError, KeyError, TypeError, IndexError, AttributeError, SyntaxError, RecursionError):
            report["status"] = "error"
        report["elapsed_ms"] = round((time.monotonic() - start) * 1000, 3)
        turn["litorne_returns"] = report
    return b"".join(json.dumps(e, separators=(",", ":")).encode() + b"\n" for e in events)
