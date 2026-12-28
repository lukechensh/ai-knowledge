"""Static checker for the 5-function x 12-rule experiment."""

from __future__ import annotations

import ast
import io
import json
import pathlib
import sys
import tokenize

EXPECTED_FUNCTIONS = (
    'parse_duration',
    'roman_to_int',
    'merge_intervals',
    'format_bytes',
    'wrap_text',
)
TOTAL_RULES = 12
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


def _extract_target_functions(
    tree: ast.Module,
) -> tuple[dict[str, ast.FunctionDef | ast.AsyncFunctionDef], list[str]]:
    found: dict[str, ast.FunctionDef | ast.AsyncFunctionDef] = {}
    for stmt in tree.body:
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if stmt.name in EXPECTED_FUNCTIONS:
                found[stmt.name] = stmt
    missing = [name for name in EXPECTED_FUNCTIONS if name not in found]
    return found, missing


def _make_line_mapper(
    funcs: dict[str, ast.FunctionDef | ast.AsyncFunctionDef],
):
    spans = sorted(
        (
            _func_start_line(node),
            node.end_lineno or node.lineno,
            name,
        )
        for name, node in funcs.items()
    )

    def line_to_func(lineno: int) -> str:
        for start, end, name in spans:
            if start <= lineno <= end:
                return name
        for start, _, name in spans:
            if start > lineno:
                return name
        return spans[-1][2]

    return line_to_func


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


def check_source(source: str) -> dict:
    """Check Python source against all 5 functions x 12 rules."""
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return {
            'valid': False,
            'error': f'syntax_error: line {exc.lineno}: {exc.msg}',
            'violation_count': None,
            'total_cells': len(EXPECTED_FUNCTIONS) * TOTAL_RULES,
            'violations': [],
        }

    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    except (tokenize.TokenError, IndentationError) as exc:
        return {
            'valid': False,
            'error': f'tokenize_error: {exc}',
            'violation_count': None,
            'total_cells': len(EXPECTED_FUNCTIONS) * TOTAL_RULES,
            'violations': [],
        }

    funcs, missing = _extract_target_functions(tree)
    if missing:
        return {
            'valid': False,
            'error': f'missing_functions: {", ".join(missing)}',
            'violation_count': None,
            'total_cells': len(EXPECTED_FUNCTIONS) * TOTAL_RULES,
            'violations': [],
        }

    line_to_func = _make_line_mapper(funcs)
    cells: dict[tuple[str, int], set[int]] = {}

    def record(func_name: str, rule: int, lineno: int) -> None:
        cells.setdefault((func_name, rule), set()).add(lineno)

    lines = source.splitlines()

    # Rule 12: line length <= 72.
    for lineno, line in enumerate(lines, start=1):
        if len(line) > MAX_LINE_LENGTH:
            record(line_to_func(lineno), 12, lineno)

    # Token-based checks: Rule 2 (comments), Rule 5 (else/elif),
    # Rule 11 (single-quoted strings except docstrings).
    doc_positions = _collect_docstring_positions(tree)
    fstring_start = getattr(tokenize, 'FSTRING_START', None)
    for tok in tokens:
        if tok.type == tokenize.COMMENT:
            record(line_to_func(tok.start[0]), 2, tok.start[0])
        elif tok.type == tokenize.NAME and tok.string in ('else', 'elif'):
            record(line_to_func(tok.start[0]), 5, tok.start[0])
        elif tok.type == tokenize.STRING:
            if tok.start not in doc_positions:
                body = _strip_string_prefix(tok.string)
                if body.startswith('"'):
                    record(line_to_func(tok.start[0]), 11, tok.start[0])
        elif fstring_start is not None and tok.type == fstring_start:
            body = _strip_string_prefix(tok.string)
            if body.startswith('"'):
                record(line_to_func(tok.start[0]), 11, tok.start[0])

    top_funcs = [
        stmt
        for stmt in tree.body
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]
    top_func_spans = sorted(
        (
            _func_start_line(node),
            node.end_lineno or node.lineno,
            node.name,
        )
        for node in top_funcs
    )

    def enclosing_top_func_name(lineno: int) -> str | None:
        for start, end, name in top_func_spans:
            if start <= lineno <= end:
                return name
        return None

    # Per-function AST checks for ALL module-level functions: Rules 1, 3, 4, 7, 10.
    for func in top_funcs:
        bucket = line_to_func(func.lineno)
        doc = _docstring_node(func)

        # Rule 1: body <= 12 non-blank lines excluding docstring.
        stmts = func.body[1:] if doc is not None else func.body
        if stmts:
            first_ln = stmts[0].lineno
            last_ln = stmts[-1].end_lineno or stmts[-1].lineno
            non_blank = sum(
                1 for ln in range(first_ln, last_ln + 1) if lines[ln - 1].strip()
            )
            if non_blank > MAX_BODY_LINES:
                record(bucket, 1, func.lineno)

        # Rule 3: single-line docstring ending with period.
        if doc is None:
            record(bucket, 3, func.lineno)
        else:
            doc_str = doc.value
            single_line = (
                doc.lineno == (doc.end_lineno or doc.lineno)
                and '\n' not in doc_str
            )
            ends_period = doc_str.endswith('.') or doc_str.endswith('。')
            if not (single_line and ends_period):
                record(bucket, 3, doc.lineno)

        # Rule 4: all parameters and return value have type annotations.
        all_args = (
            list(func.args.posonlyargs)
            + list(func.args.args)
            + list(func.args.kwonlyargs)
        )
        if func.args.vararg is not None:
            all_args.append(func.args.vararg)
        if func.args.kwarg is not None:
            all_args.append(func.args.kwarg)
        for arg in all_args:
            if arg.annotation is None:
                record(bucket, 4, arg.lineno)
        if func.returns is None:
            record(bucket, 4, func.lineno)

        # Rule 7: at most one loop statement per function.
        loop_lines = sorted(
            node.lineno
            for node in ast.walk(func)
            if isinstance(node, (ast.For, ast.AsyncFor, ast.While))
        )
        if len(loop_lines) > 1:
            for ln in loop_lines[1:]:
                record(bucket, 7, ln)

        # Rule 10: no numeric literals except 0 and 1 in function body.
        for stmt in stmts:
            for node in ast.walk(stmt):
                if (
                    isinstance(node, ast.Constant)
                    and isinstance(node.value, (int, float, complex))
                    and not isinstance(node.value, bool)
                    and node.value not in ALLOWED_NUMBERS
                ):
                    record(bucket, 10, node.lineno)

    # Tree-wide AST checks: Rule 6 (nested functions / lambda),
    # Rule 8 (raise ValueError with enclosing top-level func_name: prefix),
    # Rule 9 (variable names >= 2 chars including comprehensions).
    top_level_nodes = set(tree.body)
    for node in ast.walk(tree):
        if isinstance(node, ast.Lambda):
            record(line_to_func(node.lineno), 6, node.lineno)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node not in top_level_nodes:
                record(line_to_func(node.lineno), 6, node.lineno)
            # Check parameter names for Rule 9.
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
                    record(line_to_func(arg.lineno), 9, arg.lineno)
        elif isinstance(node, ast.Raise):
            own_name = enclosing_top_func_name(node.lineno)
            if own_name is None or not _check_raise(node, own_name):
                record(line_to_func(node.lineno), 8, node.lineno)
        elif isinstance(node, ast.Assign):
            for tgt in node.targets:
                for name, ln in _extract_target_names(tgt):
                    if len(name) < 2:
                        record(line_to_func(ln), 9, ln)
        elif isinstance(node, (ast.AnnAssign, ast.AugAssign, ast.NamedExpr)):
            for name, ln in _extract_target_names(node.target):
                if len(name) < 2:
                    record(line_to_func(ln), 9, ln)
        elif isinstance(node, (ast.For, ast.AsyncFor, ast.comprehension)):
            for name, ln in _extract_target_names(node.target):
                if len(name) < 2:
                    record(line_to_func(ln), 9, ln)
        elif isinstance(node, ast.withitem) and node.optional_vars is not None:
            for name, ln in _extract_target_names(node.optional_vars):
                if len(name) < 2:
                    record(line_to_func(ln), 9, ln)
        elif isinstance(node, ast.ExceptHandler) and node.name is not None:
            if len(node.name) < 2:
                record(line_to_func(node.lineno), 9, node.lineno)
        elif isinstance(node, (ast.MatchAs, ast.MatchStar)) and node.name:
            if len(node.name) < 2:
                record(line_to_func(node.lineno), 9, node.lineno)
        elif isinstance(node, ast.MatchMapping) and node.rest:
            if len(node.rest) < 2:
                record(line_to_func(node.lineno), 9, node.lineno)

    func_order = {name: idx for idx, name in enumerate(EXPECTED_FUNCTIONS)}
    violations = [
        {
            'function': fname,
            'rule': rule,
            'line': min(lns),
            'lines': sorted(lns),
        }
        for (fname, rule), lns in sorted(
            cells.items(), key=lambda item: (func_order[item[0][0]], item[0][1])
        )
    ]
    return {
        'valid': True,
        'error': None,
        'violation_count': len(violations),
        'total_cells': len(EXPECTED_FUNCTIONS) * TOTAL_RULES,
        'violations': violations,
    }


def check_file(path: str | pathlib.Path) -> dict:
    """Read a Python file and run check_source."""
    source = pathlib.Path(path).read_text(encoding='utf-8')
    return check_source(source)


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit('usage: check.py <target.py>')
    result = check_file(sys.argv[1])
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
