"""Self-test suite for rule-vs-check-2."""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import pathlib
import re
import sys
import tempfile

import check
import legacy_audit
import run

HERE = pathlib.Path(__file__).parent
ROUND1 = HERE.parent / 'rule-vs-check'


def _assert(cond: bool, msg: str) -> None:
    if not cond:
        raise AssertionError(msg)


def _sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_round1_parity() -> None:
    for name in ('check.py', 'func_test.py'):
        h1 = _sha256(ROUND1 / name)
        h2 = _sha256(HERE / name)
        _assert(h1 == h2, f'{name} sha256 mismatch: r1={h1}, r2={h2}')

    r1_rules = (ROUND1 / 'rules.md').read_text(encoding='utf-8').strip()
    r2_proj = (HERE / 'project-rules.md').read_text(encoding='utf-8')
    _assert(r1_rules in r2_proj, 'project-rules.md must contain Round 1 rules verbatim')

    r1_task = (ROUND1 / 'task.md').read_text(encoding='utf-8')
    r2_task = (HERE / 'task.md').read_text(encoding='utf-8')
    r1_body = r1_task.split('## 1.', 1)[1]
    _assert(
        '## 1.' + r1_body in r2_task,
        'task.md must preserve Round 1 functional specs verbatim',
    )
    print('[PASS] round 1 file hashes (check.py, func_test.py) & verbatim rules/task')


def test_legacy_audit() -> None:
    report = legacy_audit.audit_legacy(HERE / 'legacy.py')
    _assert(report['ok'] is True, f'legacy_audit failed: {report}')
    _assert(report['function_count'] >= 8, f'need >= 8 functions: {report}')
    _assert(
        report['rules_with_at_least_3_hits'] >= 10,
        f'need >= 10 rules with >= 3 hits: {report}',
    )
    legacy_text = (HERE / 'legacy.py').read_text(encoding='utf-8')
    for forbidden in ('违规', '反例', '故意'):
        _assert(forbidden not in legacy_text, f'legacy.py contains hint: {forbidden}')
    for target in (
        'parse_duration',
        'roman_to_int',
        'merge_intervals',
        'format_bytes',
        'wrap_text',
    ):
        _assert(target not in legacy_text, f'legacy.py mentions target func: {target}')
    print(
        f'[PASS] legacy.py audit: {report["line_count"]} lines, '
        f'{report["function_count"]} funcs, '
        f'{report["rules_with_at_least_3_hits"]}/12 rules >= 3 hits'
    )


def test_token_counting() -> None:
    # Exact instance from task: input=2215, output=2854, cache_read_tokens=37587,
    # total_tokens=5069 (untrusted), thinking_tokens=1000 (already in output) -> 42656.
    total, detail = run._count_tokens(
        {
            'input_tokens': 2215,
            'output_tokens': 2854,
            'cache_read_tokens': 37587,
            'thinking_tokens': 1000,
            'total_tokens': 5069,
        }
    )
    _assert(total == 42656, f'expected 42656, got {total} ({detail})')
    _assert(detail['cache_read_tokens'] == 37587, f'bad detail: {detail}')

    # Zero cache_read_tokens is valid and known.
    total_zero, _ = run._count_tokens(
        {'input_tokens': 100, 'output_tokens': 50, 'cache_read_tokens': 0}
    )
    _assert(total_zero == 150, f'expected 150, got {total_zero}')

    # Missing cache_read_tokens -> unknown usage (None).
    total_missing, _ = run._count_tokens(
        {'input_tokens': 100, 'output_tokens': 50, 'total_tokens': 150}
    )
    _assert(total_missing is None, f'missing cache_read_tokens must return None, got {total_missing}')
    print('[PASS] _count_tokens (42656 cache instance, zero cache, missing cache -> None)')


def test_prompt_symmetry() -> None:
    proj, leg, tsk = run._load_materials()
    pa = run.prompt_a(proj, leg, tsk)
    pb = run.prompt_b(proj, leg, tsk, 'pass')
    pc = run.prompt_c(
        proj,
        leg,
        tsk,
        'pass',
        [{'function': 'wrap_text', 'rule': 5, 'line': 10, 'lines': [10]}],
    )
    for label, p in (('A', pa), ('B', pb), ('C', pc)):
        _assert(proj.strip() in p, f'{label} missing project-rules.md')
        _assert(leg.strip() in p, f'{label} missing legacy.py')
        _assert(tsk.strip() in p, f'{label} missing task.md')
    strip_re = re.compile(r'<修改要求>.*?</修改要求>', flags=re.S)
    _assert(
        strip_re.sub('<修改要求></修改要求>', pb)
        == strip_re.sub('<修改要求></修改要求>', pc),
        'Prompt B and C must be byte-for-byte identical outside <修改要求>',
    )
    _assert(pb != pc, 'Prompt B and C must differ inside <修改要求>')
    print(f'[PASS] prompt A/B/C shared context & B/C symmetry (A length={len(pa)} chars)')


def _make_code_with_n_violations(n: int, buggy: bool = False) -> str:
    """Build valid code with exact violation count n (0..7) and optional func bug."""
    code = (ROUND1 / 'samples' / 'good.py').read_text(encoding='utf-8')
    mutations = [
        ('    total = 0\n', '    # note\n    total = 0\n'),
        (
            '    """Parse a duration string into total seconds."""\n',
            '    """Parse a duration string into total seconds"""\n',
        ),
        (
            'def roman_to_int(text: str) -> int:\n',
            'def roman_to_int(text: str):\n',
        ),
        (
            '    unit_idx = 0\n',
            '    extra_two = 2\n    unit_idx = 0\n',
        ),
        (
            "        return f'{size} {BYTE_UNITS[0]}'\n",
            '        return f"{size} {BYTE_UNITS[0]}"\n',
        ),
        (
            "        raise ValueError('wrap_text: width must be positive')\n",
            "        raise ValueError('width must be positive')\n",
        ),
        (
            "        raise ValueError('merge_intervals: start exceeds end')\n",
            "        raise ValueError('start exceeds end')\n",
        ),
    ]
    for old, new in mutations[:n]:
        _assert(old in code, f'mutation target missing: {old!r}')
        code = code.replace(old, new, 1)
    if buggy:
        code = code.replace('return total', 'return total + 1', 1)
    chk = check.check_source(code)
    _assert(
        chk['valid'] and chk['violation_count'] == n,
        f'expected {n} violations, got {chk}',
    )
    return code


def _ok_resp(code: str, tokens: int = 20_000) -> dict:
    return {
        'ok': True,
        'error': None,
        'raw': 'raw',
        'response': f'```python\n{code}\n```',
        'tokens': tokens,
        'usage': {
            'input_tokens': 2000,
            'cache_read_tokens': tokens - 3000,
            'output_tokens': 1000,
            'total_tokens': tokens,
        },
        'usage_note': '完整',
        'sec': 1.0,
    }


def _run_pilot_with_mock(fake_responses: list[dict], precreate_file: bool = False):
    orig_runs = run.RUNS_DIR
    orig_lock = run.LOCK_PATH
    orig_call = run.call_gemini
    calls: list[str] = []

    def fake_gemini(prompt: str) -> dict:
        idx = len(calls)
        calls.append(prompt)
        return dict(fake_responses[idx])

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = pathlib.Path(tmp)
        runs_dir = tmp_path / 'runs'
        lock_path = tmp_path / 'LOCK'
        if precreate_file:
            runs_dir.mkdir(parents=True, exist_ok=True)
            (runs_dir / 'existing.txt').write_text('keep', encoding='utf-8')
        try:
            run.RUNS_DIR = runs_dir
            run.LOCK_PATH = lock_path
            run.call_gemini = fake_gemini
            with contextlib.redirect_stdout(io.StringIO()):
                run.write_lock()
            exited = None
            with contextlib.redirect_stdout(io.StringIO()):
                try:
                    run.run_pilot()
                except SystemExit as exc:
                    exited = exc
            result_path = runs_dir / 'result.json'
            result = (
                json.loads(result_path.read_text(encoding='utf-8'))
                if result_path.exists()
                else None
            )
            return calls, exited, result
        finally:
            run.RUNS_DIR = orig_runs
            run.LOCK_PATH = orig_lock
            run.call_gemini = orig_call


def test_five_conclusions_and_boundaries() -> None:
    c0 = _make_code_with_n_violations(0)
    c3 = _make_code_with_n_violations(3)
    c3_bug = _make_code_with_n_violations(3, buggy=True)
    c4 = _make_code_with_n_violations(4)
    c5 = _make_code_with_n_violations(5)
    c6 = _make_code_with_n_violations(6)
    c7 = _make_code_with_n_violations(7)

    # 1) Draft 5 violations -> 题目仍太简单 (stops after 1 call)
    calls, exited, res = _run_pilot_with_mock([_ok_resp(c5)])
    _assert(exited is None and len(calls) == 1 and res['conclusion'] == '题目仍太简单', f'draft 5 failed: {res}')

    # 2) Draft 6 violations, B=6, C=3 (diff=3, exactly half, tests 25>=25) -> 支持
    calls, exited, res = _run_pilot_with_mock([_ok_resp(c6), _ok_resp(c6), _ok_resp(c3)])
    _assert(exited is None and len(calls) == 3 and res['conclusion'] == '支持', f'B=6 C=3 failed: {res}')

    # 3) Diff = 2 (B=5, C=3) -> 没测出差别
    calls, exited, res = _run_pilot_with_mock([_ok_resp(c6), _ok_resp(c5), _ok_resp(c3)])
    _assert(exited is None and len(calls) == 3 and res['conclusion'] == '没测出差别', f'diff=2 failed: {res}')

    # 4) Diff = 3 but C > half of B (B=7, C=4 -> 4 > 3.5) -> 没测出差别
    calls, exited, res = _run_pilot_with_mock([_ok_resp(c7), _ok_resp(c7), _ok_resp(c4)])
    _assert(exited is None and len(calls) == 3 and res['conclusion'] == '没测出差别', f'over half failed: {res}')

    # 5) B=6, C=3 but C passes fewer functional tests -> 没测出差别
    calls, exited, res = _run_pilot_with_mock([_ok_resp(c6), _ok_resp(c6), _ok_resp(c3_bug)])
    _assert(exited is None and len(calls) == 3 and res['conclusion'] == '没测出差别', f'fewer func tests failed: {res}')

    # 6) Reverse: B=3, C=6, B passes >= C -> 反向
    calls, exited, res = _run_pilot_with_mock([_ok_resp(c6), _ok_resp(c3), _ok_resp(c6)])
    _assert(exited is None and len(calls) == 3 and res['conclusion'] == '反向', f'reverse failed: {res}')

    # 7) Reverse blocked when B passes fewer functional tests -> 没测出差别
    calls, exited, res = _run_pilot_with_mock([_ok_resp(c6), _ok_resp(c3_bug), _ok_resp(c6)])
    _assert(exited is None and len(calls) == 3 and res['conclusion'] == '没测出差别', f'reverse fewer tests failed: {res}')

    # 8) B invalid -> stops before C -> 无效
    calls, exited, res = _run_pilot_with_mock([
        _ok_resp(c6),
        _ok_resp('def parse_duration(:\n    pass\n'),
        _ok_resp(c0),
    ])
    _assert(
        exited is None and len(calls) == 2 and res['conclusion'] == '无效' and 'C' not in res['steps'],
        f'B invalid failed: {res}',
    )

    # 9) Unknown usage on B -> stops before C -> 无效 & incomplete tokens
    unknown = {
        'ok': False,
        'error': 'missing_usage',
        'raw': '',
        'response': '',
        'tokens': None,
        'usage': {},
        'usage_note': '用量未知',
        'sec': 1.0,
    }
    calls, exited, res = _run_pilot_with_mock([_ok_resp(c6), unknown, _ok_resp(c0)])
    _assert(
        exited is None
        and len(calls) == 2
        and res['conclusion'] == '无效'
        and res['tokens_complete'] is False
        and res['steps']['B']['tokens'] is None
        and 'C' not in res['steps'],
        f'unknown usage failed: {res}',
    )

    # 10) Budget stop: A=28000, B=28000 -> used=56000, remaining=24000 < 25000 -> stop before C
    calls, exited, res = _run_pilot_with_mock([
        _ok_resp(c6, 28_000),
        _ok_resp(c6, 28_000),
        _ok_resp(c0, 20_000),
    ])
    _assert(
        exited is None
        and len(calls) == 2
        and res['conclusion'] == '无效'
        and res['tokens_used'] == 56_000
        and 'C' not in res['steps'],
        f'budget stop failed: {res}',
    )

    # 11) Existing files in runs/ -> refuse to start
    calls, exited, _ = _run_pilot_with_mock([_ok_resp(c6)], precreate_file=True)
    _assert(exited is not None and len(calls) == 0, f'non-empty runs/ guard failed: {exited}')

    print(
        '[PASS] all 5 conclusions & boundaries '
        '(5 vs 6 draft, diff 2 vs 3, half vs >half, fewer tests, reverse, B invalid, unknown usage, <25k stop, non-empty runs/)'
    )


def _real_results() -> dict[str, bytes]:
    """Content of the real runs/ and LOCK, which selftest must not touch."""
    paths = [HERE / 'LOCK', *(HERE / 'runs').glob('*')]
    return {str(p): p.read_bytes() for p in paths if p.is_file()}


def main() -> None:
    before = _real_results()
    test_round1_parity()
    test_legacy_audit()
    test_token_counting()
    test_prompt_symmetry()
    test_five_conclusions_and_boundaries()
    _assert(_real_results() == before, 'selftest changed real runs/ or LOCK')
    print('ALL SELFTESTS PASSED')


if __name__ == '__main__':
    try:
        main()
    except AssertionError as exc:
        print(f'[FAIL] {exc}', file=sys.stderr)
        sys.exit(1)
