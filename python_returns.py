"""Conservative, local edits to two explicit return shapes. Never execute the draft."""
import ast
import re

from python_repair import FENCED, NAME, SIGNATURE


def contract(ticket):
    """Recognize one field from a simple, non-nested output description."""
    text = " ".join(ticket.replace("’", "'").replace(chr(96), "").split())
    requests = list(re.finditer(
        r"(?:^|[.!?;] )(?i:retourne[rz]?|renvoyer|renvoie|returns?) "
        r"(?:(?i:un objet|un dictionnaire|a dictionary|an object) )?\{([^{}]{1,1000})\}", text))
    if len(requests) != 1:
        return None
    request = requests[0]
    suffix = text[request.end():].split(".", 1)[0].lower()
    fields = {}
    for part in re.split(r""",\s*(?=["'][A-Za-z_]\w*["']\s*:)""", request[1]):
        match = re.fullmatch(r"""["'](""" + NAME + r""")["']\s*:\s*(.+)""", part.strip())
        if not match or match[1] in fields:
            return None
        fields[match[1]] = match[2].strip()
    candidates = []
    for key, desc in fields.items():
        low = desc.lower()
        if re.search(r"\b(?:ou|or|sauf|except|pas|not|instead|sinon)\b", low + " " + suffix):
            continue
        records = re.fullmatch(r"(?:une? |a )?listes? d(?:e |')(?:objets|dictionnaires)(?: json)?"
                               r"|(?:a )?list of (?:json )?(?:objects|dicts|dictionaries)", low)
        listed = re.match(r"listes? (?:des? |d')(\w+)", low)
        element = re.match(r",? (?:un|une) (\w+) (?:est|étant) (?:un objet|un dictionnaire)\b", suffix)
        if records or (listed and element and listed[1] in (element[1], element[1] + "s")):
            candidates.append((key, "objects", None))
        # Never guess the axis of aggregation from the field's name.
        totals = re.fullmatch(
            r"(?i:(?:(?:une? )?liste (?:de |d'))?(?:nombres?|comptes?|totaux|total|counts?|totals?)"
            r"(?: [\w'-]+){0,7} (?:par|pour chaque|per|for each) [\w'-]+"
            r" (?:dans l'ordre (?:de |des? |d')|in the order of |in ))(" + NAME + r")(?i: order)?", desc)
        if totals and len(re.findall(r"\b(?:par|pour chaque|per|for each|chaque|each)\b", low)) == 1:
            candidates.append((key, "counts", totals[1]))
    return candidates[0] if len(candidates) == 1 else None


def named(node, name):
    return isinstance(node, ast.Name) and node.id == name


def assigns(stmt, name):
    return isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and named(stmt.targets[0], name)


def references(tree, name):
    return {n for n in ast.walk(tree) if named(n, name)}


def collector(fn, field):
    """Require one local list, one direct append and only the stated return sites."""
    outputs = []
    for ret in (n for n in ast.walk(fn) if isinstance(n, ast.Return)):
        obj = ret.value
        if not isinstance(obj, ast.Dict) or not all(isinstance(k, ast.Constant) and isinstance(k.value, str)
                                                   for k in obj.keys):
            return None
        keys = [k.value for k in obj.keys]
        if len(set(keys)) != len(keys) or field not in keys:
            return None
        outputs.append(obj.values[keys.index(field)])
    if not outputs or not isinstance(outputs[0], ast.Name):
        return None
    name = outputs[0].id
    if not all(named(n, name) for n in outputs):
        return None
    init = None
    for stmt in fn.body:
        if assigns(stmt, name) and isinstance(stmt.value, ast.List) and not stmt.value.elts:
            init = stmt
        if not init or not isinstance(stmt, (ast.For, ast.While)):
            continue
        for line in stmt.body:
            if not isinstance(line, ast.Expr) or not isinstance(line.value, ast.Call):
                continue
            call = line.value
            if (isinstance(call.func, ast.Attribute) and call.func.attr == "append"
                    and named(call.func.value, name) and len(call.args) == 1 and not call.keywords
                    and references(fn, name) == {init.targets[0], call.func.value, *outputs}):
                return init, stmt, line
    return None


def edit_object(fn, loop, line):
    """A plain projection drops the key. Retain the same lookup and iteration order."""
    call = line.value
    site, old = None, call.args[0]
    if isinstance(old, ast.Name):
        sites = [s for s in loop.body if assigns(s, old.id) and s.lineno < line.lineno]
        if len(sites) != 1 or references(fn, old.id) != {old, sites[0].targets[0]}:
            return None
        site, old = sites[0], sites[0].value
    if not isinstance(old, ast.ListComp) or len(old.generators) != 1:
        return None
    gen, value = old.generators[0], old.elt
    if (gen.ifs or gen.is_async or not isinstance(gen.target, ast.Name) or not isinstance(gen.iter, ast.Name)
            or not isinstance(value, ast.Subscript) or not isinstance(value.value, ast.Name)
            or not named(value.slice, gen.target.id)):
        return None
    k, source, keys = gen.target.id, value.value.id, gen.iter.id
    if len({k, source, keys}) != 3 or not all(s.isascii() for s in (k, source, keys)):
        return None
    # A subscript alone could just as well be indexing a list.
    mappings = [s for s in fn.body + loop.body if assigns(s, source) and s.lineno < old.lineno
                and isinstance(s.value, (ast.Dict, ast.DictComp))]
    if len(mappings) != 1 or any(n is not mappings[0].targets[0] and not isinstance(n.ctx, ast.Load)
                                  for n in references(fn, source)):
        return None
    new = ast.DictComp(key=ast.Name(id=k, ctx=ast.Load()), value=value, generators=old.generators)
    if site is None:
        call.args[0] = new
    else:
        site.value = new
    return [(old, "{" + f"{k}: {source}[{k}] for {k} in {keys}" + "}")]


def length(node, axis):
    return (isinstance(node, ast.Call) and named(node.func, "len") and not node.keywords
            and len(node.args) == 1 and named(node.args[0], axis))


def counts_index(loop, axis, index):
    if not isinstance(loop, ast.For) or not isinstance(loop.iter, ast.Call):
        return False
    call = loop.iter
    if call.keywords or len(call.args) != 1:
        return False
    stores = [n for n in references(loop, index) if not isinstance(n.ctx, ast.Load)]
    if len(stores) != 1:
        return False
    if named(call.func, "enumerate") and named(call.args[0], axis):
        return (isinstance(loop.target, ast.Tuple) and len(loop.target.elts) == 2
                and isinstance(loop.target.elts[1], ast.Name)
                and named(loop.target.elts[0], index))
    return named(call.func, "range") and length(call.args[0], axis) and named(loop.target, index)


def edit_counts(fn, init, loop, line, axis):
    """Reuse the accumulator instead of appending one independent vector per input."""
    row = line.value.args[0]
    names = {p.arg for p in fn.args.args}
    if (not isinstance(row, ast.Name) or not isinstance(loop, ast.For) or not isinstance(loop.iter, ast.Name)
            or loop.iter.id == axis or loop.iter.id not in names or axis not in names
            or row.id in names or init.targets[0].id in names
            or any(isinstance(n, ast.Return) and n is not fn.body[-1] for n in ast.walk(fn))
            or any(isinstance(n, (ast.Break, ast.Continue, ast.Try)) for n in ast.walk(loop))):
        return None
    if (names | {fn.name}).intersection(("len", "enumerate", "range")) or any(
            isinstance(n, ast.Name) and n.id in ("len", "enumerate", "range") and not isinstance(n.ctx, ast.Load)
            for n in ast.walk(fn)):
        return None
    starts = [s for s in loop.body if assigns(s, row.id)]
    if len(starts) != 1:
        return None
    start = starts[0]
    zeros = start.value
    if (not isinstance(zeros, ast.BinOp) or not isinstance(zeros.op, ast.Mult)
            or not isinstance(zeros.left, ast.List) or len(zeros.left.elts) != 1
            or not isinstance(zeros.left.elts[0], ast.Constant) or type(zeros.left.elts[0].value) is not int
            or zeros.left.elts[0].value != 0 or not length(zeros.right, axis)):
        return None
    for inner in loop.body:
        if not (isinstance(inner, ast.For) and start.lineno < inner.lineno < line.lineno):
            continue
        for inc in ast.walk(inner):
            if (not isinstance(inc, ast.AugAssign) or not isinstance(inc.op, ast.Add)
                    or not isinstance(inc.value, ast.Constant) or type(inc.value.value) is not int
                    or inc.value.value != 1 or not isinstance(inc.target, ast.Subscript)
                    or not named(inc.target.value, row.id) or not isinstance(inc.target.slice, ast.Name)
                    or not counts_index(inner, axis, inc.target.slice.id)):
                continue
            if references(fn, row.id) != {start.targets[0], inc.target.value, row}:
                return None
            # Hoisting len(axis) is safe only for a stable, read-only parameter.
            call = inner.iter
            arg = call.args[0]
            reads = {zeros.right.args[0], arg if named(arg, axis) else arg.args[0]}
            reads.update(n.value for n in ast.walk(inner) if isinstance(n, ast.Subscript)
                         and isinstance(n.ctx, ast.Load) and named(n.value, axis)
                         and named(n.slice, inc.target.slice.id))
            if references(fn, axis) != reads:
                return None
            name = init.targets[0].id
            if not name.isascii() or not axis.isascii():
                return None
            changes = [(init.value, f"[0] * len({axis})"), (zeros, name), (line, "")]
            init.value = zeros
            start.value = ast.Name(id=name, ctx=ast.Load())
            loop.body.remove(line)
            return changes
    return None


def rewrite(code, tree, changes):
    # AST offsets count UTF-8 bytes. Reject other edits, including hidden statements.
    lines = code.encode().split(b"\n")
    for node, replacement in changes:
        if node.lineno != node.end_lineno:
            return None
        i = node.lineno - 1
        line = lines[i]
        if not replacement:
            if line[:node.col_offset].strip() or line[node.end_col_offset:].strip():
                return None
            lines[i] = b""
        else:
            lines[i] = line[:node.col_offset] + replacement.encode() + line[node.end_col_offset:]
    result = b"\n".join(lines).decode()
    if ast.dump(ast.parse(result, feature_version=9)) == ast.dump(tree):
        return result
    return None


def repair(ticket, answer):
    """Return one verified update or keep the entire post-declaration draft."""
    if len(ticket) > 32768 or len(answer) > 32768 or "\r" in answer:
        return None
    shape = contract(ticket)
    signatures = SIGNATURE.findall(ticket)
    block = FENCED.fullmatch(answer.strip())
    if not shape or len(signatures) != 1 or not block or answer.count(chr(96) * 3) != 2:
        return None
    field, kind, axis = shape
    name, args = signatures[0]
    code = block[1]
    tree = ast.parse(code, feature_version=9)
    funcs = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
    if (len(funcs) != 1 or any(not isinstance(n, (ast.FunctionDef, ast.Import, ast.ImportFrom))
                              for n in tree.body)):
        return None
    fn = funcs[0]
    params = fn.args
    if (fn.name != name or fn.decorator_list or params.posonlyargs or params.vararg or params.kwonlyargs
            or params.kwarg or params.defaults
            or [a.arg for a in params.args] != [p.strip() for p in args.split(",") if p.strip()]):
        return None
    for node in ast.walk(tree):
        if node is fn:
            continue
        if isinstance(node, (ast.Global, ast.Nonlocal, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef,
                             ast.Yield, ast.YieldFrom, ast.NamedExpr, ast.ExceptHandler)):
            return None
        if isinstance(node, (ast.Import, ast.ImportFrom)) and node not in tree.body:
            return None
        if isinstance(node, ast.alias) and (node.asname or node.name.split(".")[0]) in ("*", "len", "range", "enumerate"):
            return None
    found = collector(fn, field)
    if not found:
        return None
    init, loop, line = found
    edits = (edit_object(fn, loop, line) if kind == "objects"
             else edit_counts(fn, init, loop, line, axis))
    if not edits:
        return None
    result = rewrite(code, tree, edits)
    if result is None:
        return None
    offset = len(answer) - len(answer.lstrip()) + block.start(1)
    return answer[:offset] + result + answer[offset + len(code):], kind
