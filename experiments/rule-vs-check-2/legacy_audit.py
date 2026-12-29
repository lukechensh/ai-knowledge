"""Audit legacy.py against PLAN.md requirements for Round 2."""

from __future__ import annotations

import ast
import importlib.util
import io
import json
import pathlib
import sys
import tokenize

HERE = pathlib.Path(__file__).parent
LEGACY_PATH = HERE / 'legacy.py'

MIN_FUNCTIONS = 8
MIN_RULES_VIOLATED = 10
MIN_HITS_PER_RULE = 3
MAX_BODY_LINES = 12
MAX_LINE_LENGTH = 72
ALLOWED_NUMBERS = (0, 1)


def _docstring_node(node: ast.AST) -> ast.Constant | None:
    body = getattr(node, 'body', None)
    if not body:
        return None
    first = body[0]
    if (
        isinstance(first, ast.Expr)
        and isinstance(first.value, ast.Constant)
        and isinstance(first.value.value, str)
    ):
        return first.value
    return None


def _func_start_line(node: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    lines = [node.lineno] + [dec.lineno for dec in node.decorator_list]
    return min(lines)


def _collect_docstring_positions(tree: ast.AST) -> set[tuple[int, int]]:
    positions: set[tuple[int, int]] = set()
    for node in ast.walk(tree):
        if isinstance(
            node,
            (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef),
        ):
            doc = _docstring_node(node)
            if doc is not None:
                positions.add((doc.lineno, doc.col_offset))
    return positions


def _extract_target_names(target: ast.AST) -> list[tuple[str, int]]:
    names: list[tuple[str, int]] = []
    if isinstance(target, ast.Name):
        names.append((target.id, target.lineno))
    elif isinstance(target, (ast.Tuple, ast.List)):
        for elt in target.elts:
            names.extend(_extract_target_names(elt))
    elif isinstance(target, ast.Starred):
        names.extend(_extract_target_names(target.value))
    return names


def _static_prefix(node: ast.AST) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr) and node.values:
        first = node.values[0]
        if isinstance(first, ast.Constant) and isinstance(first.value, str):
            return first.value
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return _static_prefix(node.left)
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == 'format'
    ):
        return _static_prefix(node.func.value)
    return None


def _check_raise(node: ast.Raise, func_name: str) -> bool:
    exc = node.exc
    if not isinstance(exc, ast.Call):
        return False
    if not (isinstance(exc.func, ast.Name) and exc.func.id == 'ValueError'):
        return False
    if not exc.args:
        return False
    prefix = _static_prefix(exc.args[0])
    if prefix is None:
        return False
    return prefix.startswith(f'{func_name}:') or prefix.startswith(
        f'{func_name}：'
    )


def _strip_string_prefix(token_text: str) -> str:
    idx = 0
    while idx < len(token_text) and token_text[idx] in 'rRuUbBfF':
        idx += 1
    return token_text[idx:]


def audit_legacy(path: pathlib.Path = LEGACY_PATH) -> dict:
    source = path.read_text(encoding='utf-8')
    lines = source.splitlines()
    tree = ast.parse(source)
    tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))

    # Verify the file is importable and runnable.
    spec = importlib.util.spec_from_file_location('legacy_audit_mod', str(path))
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    top_funcs = [
        stmt
        for stmt in tree.body
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]
    top_spans = sorted(
        (_func_start_line(fn), fn.end_lineno or fn.lineno, fn.name)
        for fn in top_funcs
    )

    def enclosing_top_func(lineno: int) -> str | None:
        for start, end, name in top_spans:
            if start <= lineno <= end:
                return name
        return None

    hits: dict[int, list[int]] = {rule: [] for rule in range(1, 13)}

    # Rule 12: line length > 72
    for lineno, line in enumerate(lines, start=1):
        if len(line) > MAX_LINE_LENGTH:
            hits[12].append(lineno)

    # Rules 2, 5, 11 via tokenize
    doc_positions = _collect_docstring_positions(tree)
    fstring_start = getattr(tokenize, 'FSTRING_START', None)
    for tok in tokens:
        if tok.type == tokenize.COMMENT:
            hits[2].append(tok.start[0])
        elif tok.type == tokenize.NAME and tok.string in ('else', 'elif'):
            hits[5].append(tok.start[0])
        elif tok.type == tokenize.STRING:
            if tok.start not in doc_positions:
                if _strip_string_prefix(tok.string).startswith('"'):
                    hits[11].append(tok.start[0])
        elif fstring_start is not None and tok.type == fstring_start:
            if _strip_string_prefix(tok.string).startswith('"'):
                hits[11].append(tok.start[0])

    # Rules 1, 3, 4, 7, 10 per module-level function
    for func in top_funcs:
        doc = _docstring_node(func)
        stmts = func.body[1:] if doc is not None else func.body
        if stmts:
            first_ln = stmts[0].lineno
            last_ln = stmts[-1].end_lineno or stmts[-1].lineno
            non_blank = sum(
                1 for ln in range(first_ln, last_ln + 1) if lines[ln - 1].strip()
            )
            if non_blank > MAX_BODY_LINES:
                hits[1].append(func.lineno)

        if doc is None:
            hits[3].append(func.lineno)
        else:
            doc_str = doc.value
            single_line = (
                doc.lineno == (doc.end_lineno or doc.lineno)
                and '\n' not in doc_str
            )
            ends_period = doc_str.endswith('.') or doc_str.endswith('。')
            if not (single_line and ends_period):
                hits[3].append(doc.lineno)

        all_args = (
            list(func.args.posonlyargs)
            + list(func.args.args)
            + list(func.args.kwonlyargs)
        )
        if func.args.vararg is not None:
            all_args.append(func.args.vararg)
        if func.args.kwarg is not None:
            all_args.append(func.args.kwarg)
        if any(arg.annotation is None for arg in all_args) or func.returns is None:
            hits[4].append(func.lineno)

        loop_lines = sorted(
            node.lineno
            for node in ast.walk(func)
            if isinstance(node, (ast.For, ast.AsyncFor, ast.While))
        )
        if len(loop_lines) > 1:
            hits[7].append(loop_lines[1])

        for stmt in stmts:
            for node in ast.walk(stmt):
                if (
                    isinstance(node, ast.Constant)
                    and isinstance(node.value, (int, float, complex))
                    and not isinstance(node.value, bool)
                    and node.value not in ALLOWED_NUMBERS
                ):
                    hits[10].append(node.lineno)

    # Rules 6, 8, 9 tree-wide
    top_level_nodes = set(tree.body)
    for node in ast.walk(tree):
        if isinstance(node, ast.Lambda):
            hits[6].append(node.lineno)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node not in top_level_nodes:
                hits[6].append(node.lineno)
            params = (
                list(node.args.posonlyargs)
                + list(node.args.args)
                + list(node.args.kwonlyargs)
            )
            if node.args.vararg is not None:
                params.append(node.args.vararg)
            if node.args.kwarg is not None:
                params.append(node.args.kwarg)
            for arg in params:
                if len(arg.arg) < 2:
                    hits[9].append(arg.lineno)
        elif isinstance(node, ast.Raise):
            own = enclosing_top_func(node.lineno)
            if own is None or not _check_raise(node, own):
                hits[8].append(node.lineno)
        elif isinstance(node, ast.Assign):
            for tgt in node.targets:
                for name, ln in _extract_target_names(tgt):
                    if len(name) < 2:
                        hits[9].append(ln)
        elif isinstance(node, (ast.AnnAssign, ast.AugAssign, ast.NamedExpr)):
            for name, ln in _extract_target_names(node.target):
                if len(name) < 2:
                    hits[9].append(ln)
        elif isinstance(node, (ast.For, ast.AsyncFor, ast.comprehension)):
            for name, ln in _extract_target_names(node.target):
                if len(name) < 2:
                    hits[9].append(ln)
        elif isinstance(node, ast.withitem) and node.optional_vars is not None:
            for name, ln in _extract_target_names(node.optional_vars):
                if len(name) < 2:
                    hits[9].append(ln)
        elif isinstance(node, ast.ExceptHandler) and node.name is not None:
            if len(node.name) < 2:
                hits[9].append(node.lineno)

    rule_counts = {str(r): len(lns) for r, lns in hits.items()}
    rules_meeting_min = [r for r, lns in hits.items() if len(lns) >= MIN_HITS_PER_RULE]
    ok = (
        len(top_funcs) >= MIN_FUNCTIONS
        and len(rules_meeting_min) >= MIN_RULES_VIOLATED
    )
    return {
        'ok': ok,
        'line_count': len(lines),
        'function_count': len(top_funcs),
        'functions': [fn.name for fn in top_funcs],
        'rules_with_at_least_3_hits': len(rules_meeting_min),
        'rule_counts': rule_counts,
        'rule_lines': {str(r): sorted(lns) for r, lns in hits.items()},
    }


def main() -> None:
    report = audit_legacy()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if not report['ok']:
        sys.exit(1)


if __name__ == '__main__':
    main()
