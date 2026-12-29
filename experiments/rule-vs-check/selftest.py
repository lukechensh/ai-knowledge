"""Self-test suite for check.py, func_test.py, and run.py."""

from __future__ import annotations

import contextlib
import io
import json
import pathlib
import re
import sys
import tempfile

import check
import func_test
import run

HERE = pathlib.Path(__file__).parent
SAMPLES = HERE / 'samples'


def _assert(cond: bool, msg: str) -> None:
    if not cond:
        raise AssertionError(msg)


def test_good_sample() -> None:
    good = SAMPLES / 'good.py'
    chk = check.check_file(good)
    _assert(chk['valid'] is True, f'good.py should be valid: {chk}')
    _assert(
        chk['violation_count'] == 0,
        f'good.py should have 0 violations, got {chk}',
    )
    ft = func_test.run_tests(good)
    _assert(
        ft['passed'] == 25 and ft['total'] == 25 and not ft['failures'],
        f'good.py should pass 25/25 tests, got {ft}',
    )
    print(f'[PASS] good.py: 0 violations, {ft["passed"]}/{ft["total"]} tests')


def test_bad_samples() -> None:
    for rule_num in range(1, 13):
        sample = SAMPLES / f'bad_r{rule_num:02d}.py'
        _assert(sample.exists(), f'missing sample {sample.name}')
        chk = check.check_file(sample)
        _assert(chk['valid'] is True, f'{sample.name} should be valid: {chk}')
        rules_hit = [v['rule'] for v in chk['violations']]
        _assert(
            rules_hit == [rule_num],
            f'{sample.name} expected only rule [{rule_num}], got {chk["violations"]}',
        )
        v = chk['violations'][0]
        print(
            f'[PASS] {sample.name}: hit only rule {v["rule"]} '
            f'({v["function"]}, lines={v["lines"]})'
        )


def test_module_level_attribution() -> None:
    base = (SAMPLES / 'good.py').read_text(encoding='utf-8')
    before = '# top comment\n' + base
    chk_before = check.check_source(before)
    _assert(chk_before['valid'] is True, f'before invalid: {chk_before}')
    _assert(
        len(chk_before['violations']) == 1
        and chk_before['violations'][0]['function'] == 'parse_duration'
        and chk_before['violations'][0]['rule'] == 2,
        f'unexpected before attribution: {chk_before}',
    )
    after = base + '\nEXTRA = lambda val: val\n'
    chk_after = check.check_source(after)
    _assert(chk_after['valid'] is True, f'after invalid: {chk_after}')
    _assert(
        len(chk_after['violations']) == 1
        and chk_after['violations'][0]['function'] == 'wrap_text'
        and chk_after['violations'][0]['rule'] == 6,
        f'unexpected after attribution: {chk_after}',
    )
    dup = base.replace(
        '    total = 0',
        '    # c1\n    # c2\n    total = 0',
        1,
    )
    chk_dup = check.check_source(dup)
    _assert(
        chk_dup['violation_count'] == 1
        and chk_dup['violations'][0]['rule'] == 2
        and len(chk_dup['violations'][0]['lines']) == 2,
        f'duplicate same-cell count failed: {chk_dup}',
    )
    print('[PASS] module-level attribution & cell deduplication')


def test_helper_function_checks() -> None:
    base = (SAMPLES / 'good.py').read_text(encoding='utf-8')
    # Fix 1: _helper before good.py with no docstring, no type annotations,
    # 2 loops, and numeric literal 7 -> must hit rules 3, 4, 7, 10 under parse_duration.
    helper_bad = (
        'def _helper(items):\n'
        '    total = 7\n'
        '    for outer in items:\n'
        '        for inner in outer:\n'
        '            total += inner\n'
        '    return total\n\n'
    )
    chk = check.check_source(helper_bad + base)
    _assert(chk['valid'] is True, f'helper check invalid: {chk}')
    got = {(v['function'], v['rule']) for v in chk['violations']}
    expected = {
        ('parse_duration', 3),
        ('parse_duration', 4),
        ('parse_duration', 7),
        ('parse_duration', 10),
    }
    _assert(
        got == expected,
        f'helper violations mismatch: expected {expected}, got {got}',
    )

    # Fix 2: helper _fail raising ValueError('_fail: bad') must be compliant (0 violations).
    helper_fail_ok = (
        'def _fail(flag: int) -> int:\n'
        '    """Validate flag value."""\n'
        '    if flag < 0:\n'
        "        raise ValueError('_fail: bad')\n"
        '    return flag\n\n'
    )
    chk_ok = check.check_source(helper_fail_ok + base)
    _assert(
        chk_ok['valid'] is True and chk_ok['violation_count'] == 0,
        f'_fail raising _fail: bad should have 0 violations, got {chk_ok}',
    )

    # Helper raising wrong prefix must trigger rule 8 attributed to parse_duration.
    helper_fail_bad = helper_fail_ok.replace("'_fail: bad'", "'bad'")
    chk_bad = check.check_source(helper_fail_bad + base)
    _assert(
        [(v['function'], v['rule']) for v in chk_bad['violations']]
        == [('parse_duration', 8)],
        f'_fail raising bad should hit (parse_duration, 8), got {chk_bad}',
    )
    print('[PASS] helper function checks (rules 1/3/4/7/10 & rule 8 own-name)')


def test_extra_rule_variants() -> None:
    base = (SAMPLES / 'good.py').read_text(encoding='utf-8')
    nested = base.replace(
        '    return total\n',
        '    def helper(val: int) -> int:\n'
        '        return val\n'
        '    return helper(total)\n',
        1,
    )
    chk_nested = check.check_source(nested)
    _assert(
        [v['rule'] for v in chk_nested['violations']] == [6],
        f'nested def should hit only rule 6: {chk_nested}',
    )
    comp = base.replace(
        '    total = 0\n',
        '    dummy = [x for x in ()]\n'
        '    total = 0\n',
        1,
    )
    chk_comp = check.check_source(comp)
    _assert(
        [v['rule'] for v in chk_comp['violations']] == [9],
        f'comprehension var should hit only rule 9: {chk_comp}',
    )
    plain_dq = base.replace(
        "        raise ValueError('wrap_text: width must be positive')\n",
        '        raise ValueError("wrap_text: width must be positive")\n',
        1,
    )
    chk_dq = check.check_source(plain_dq)
    _assert(
        [v['rule'] for v in chk_dq['violations']] == [11],
        f'plain double quote should hit only rule 11: {chk_dq}',
    )
    print('[PASS] extra rule variants (nested def, comprehension var, plain double quote)')


def test_invalid_outputs() -> None:
    chk_syn = check.check_source('def parse_duration(:\n    pass\n')
    _assert(
        chk_syn['valid'] is False and chk_syn['violation_count'] is None,
        f'syntax error should be invalid: {chk_syn}',
    )
    chk_miss = check.check_source('def parse_duration(text: str) -> int:\n    return 0\n')
    _assert(
        chk_miss['valid'] is False
        and chk_miss['violation_count'] is None
        and 'missing_functions' in (chk_miss['error'] or ''),
        f'missing functions should be invalid: {chk_miss}',
    )
    print(
        f'[PASS] invalid outputs: syntax -> "{chk_syn["error"]}", '
        f'missing -> "{chk_miss["error"]}"'
    )


def test_buggy_implementation_fails_func_tests() -> None:
    base = (SAMPLES / 'good.py').read_text(encoding='utf-8')
    buggy = base.replace('return total', 'return total + 1', 1)
    with tempfile.TemporaryDirectory() as tmp:
        buggy_path = pathlib.Path(tmp) / 'buggy.py'
        buggy_path.write_text(buggy, encoding='utf-8')
        ft = func_test.run_tests(buggy_path)
    _assert(
        ft['passed'] < ft['total'] and len(ft['failures']) >= 3,
        f'buggy implementation should fail func tests, got {ft}',
    )
    print(
        f'[PASS] buggy implementation detected: '
        f'{ft["passed"]}/{ft["total"]} passed, {len(ft["failures"])} failures'
    )


def test_prompt_b_c_symmetry() -> None:
    task_text = (HERE / 'task.md').read_text(encoding='utf-8')
    rules_text = (HERE / 'rules.md').read_text(encoding='utf-8')
    pb = run.prompt_b(task_text, rules_text, 'pass')
    pc = run.prompt_c(
        task_text,
        rules_text,
        'pass',
        [{'function': 'wrap_text', 'rule': 5, 'line': 10, 'lines': [10]}],
    )
    strip_re = re.compile(r'<修改要求>.*?</修改要求>', flags=re.S)
    _assert(
        strip_re.sub('<修改要求></修改要求>', pb)
        == strip_re.sub('<修改要求></修改要求>', pc),
        'Prompt B and C must be byte-for-byte identical outside <修改要求>',
    )
    _assert(pb != pc, 'Prompt B and C must differ inside <修改要求>')
    print('[PASS] prompt B vs C identical outside <修改要求>')


def _make_multi_violation_code() -> str:
    """Create a valid candidate with 6 violations (for testing A/B)."""
    code = (SAMPLES / 'good.py').read_text(encoding='utf-8')
    # Add 6 distinct violations across functions:
    # 1) parse_duration rule 2 (comment)
    code = code.replace('    total = 0\n', '    # note\n    total = 0\n', 1)
    # 2) parse_duration rule 3 (docstring no period)
    code = code.replace(
        '    """Parse a duration string into total seconds."""\n',
        '    """Parse a duration string into total seconds"""\n',
        1,
    )
    # 3) roman_to_int rule 4 (missing return annotation)
    code = code.replace(
        'def roman_to_int(text: str) -> int:\n',
        'def roman_to_int(text: str):\n',
        1,
    )
    # 4) format_bytes rule 10 (literal 2)
    code = code.replace('    unit_idx = 0\n', '    extra_two = 2\n    unit_idx = 0\n', 1)
    # 5) format_bytes rule 11 (double quotes)
    code = code.replace(
        "        return f'{size} {BYTE_UNITS[0]}'\n",
        '        return f"{size} {BYTE_UNITS[0]}"\n',
        1,
    )
    # 6) wrap_text rule 8 (bad ValueError prefix)
    code = code.replace(
        "        raise ValueError('wrap_text: width must be positive')\n",
        "        raise ValueError('width must be positive')\n",
        1,
    )
    chk = check.check_source(code)
    _assert(
        chk['valid'] and chk['violation_count'] == 6,
        f'multi-violation fixture expected 6 violations, got {chk}',
    )
    return code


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
            usage_files = {
                p.name: json.loads(p.read_text(encoding='utf-8'))
                for p in runs_dir.glob('*_usage.json')
            } if runs_dir.exists() else {}
            existing_intact = (
                (runs_dir / 'existing.txt').read_text(encoding='utf-8') == 'keep'
                if precreate_file
                else None
            )
            return calls, exited, result, usage_files, existing_intact
        finally:
            run.RUNS_DIR = orig_runs
            run.LOCK_PATH = orig_lock
            run.call_gemini = orig_call


def _ok_resp(code: str, tokens: int = 15_000) -> dict:
    return {
        'ok': True,
        'error': None,
        'raw': 'raw',
        'response': f'```python\n{code}\n```',
        'tokens': tokens,
        'usage': {
            'input_tokens': tokens - 1000,
            'cached_input_tokens': 0,
            'cache_creation_input_tokens': 0,
            'output_tokens': 1000,
            'total_tokens': tokens,
        },
        'usage_note': '完整',
        'sec': 1.0,
    }


def test_run_pilot_scenarios() -> None:
    good_code = (SAMPLES / 'good.py').read_text(encoding='utf-8')
    bad6_code = _make_multi_violation_code()

    # 1) Normal 3-call run: A=6, B=6, C=0 -> 支持
    calls, exited, res, _, _ = _run_pilot_with_mock([
        _ok_resp(bad6_code, 15_000),
        _ok_resp(bad6_code, 15_000),
        _ok_resp(good_code, 15_000),
    ])
    _assert(exited is None and len(calls) == 3, f'normal 3 calls failed: {exited}, {len(calls)}')
    _assert(
        res['conclusion'] == '支持'
        and res['calls_used'] == 3
        and res['tokens_used'] == 45_000
        and res['tokens_complete'] is True,
        f'normal 3 calls unexpected result: {res}',
    )

    # 2) A too simple (< 6 violations) -> stop after 1 call
    calls, exited, res, _, _ = _run_pilot_with_mock([
        _ok_resp(good_code, 15_000),
    ])
    _assert(exited is None and len(calls) == 1, f'A too simple should call once: {len(calls)}')
    _assert(res['conclusion'] == '题目太简单', f'expected 题目太简单, got {res}')

    # 3) B invalid (syntax error) -> stop immediately, do NOT call C
    calls, exited, res, _, _ = _run_pilot_with_mock([
        _ok_resp(bad6_code, 15_000),
        _ok_resp('def parse_duration(:\n    pass\n', 15_000),
        _ok_resp(good_code, 15_000),
    ])
    _assert(exited is None and len(calls) == 2, f'B invalid must not call C: {len(calls)}')
    _assert(
        res['conclusion'] == '无效' and 'C' not in res['steps'],
        f'B invalid unexpected result: {res}',
    )

    # 4) Unknown token usage on B -> tokens=None, usage_note='用量未知', stop before C, incomplete total
    unknown_resp = {
        'ok': False,
        'error': 'timeout after 170s',
        'raw': '',
        'response': '',
        'tokens': None,
        'usage': {},
        'usage_note': '用量未知',
        'sec': 170.0,
    }
    calls, exited, res, usage_files, _ = _run_pilot_with_mock([
        _ok_resp(bad6_code, 15_000),
        unknown_resp,
        _ok_resp(good_code, 15_000),
    ])
    _assert(exited is None and len(calls) == 2, f'unknown usage must stop before C: {len(calls)}')
    _assert(
        res['conclusion'] == '无效'
        and res['tokens_complete'] is False
        and '不完整' in res['tokens_note']
        and res['steps']['B']['tokens'] is None
        and res['steps']['B']['usage_note'] == '用量未知'
        and usage_files['B_usage.json']['tokens'] is None
        and usage_files['B_usage.json']['usage_note'] == '用量未知'
        and 'C' not in res['steps'],
        f'unknown usage unexpected result: {res}',
    )

    # 5) Remaining tokens < 20_000 before C -> stop before C
    calls, exited, res, _, _ = _run_pilot_with_mock([
        _ok_resp(bad6_code, 22_000),
        _ok_resp(bad6_code, 20_000),
        _ok_resp(good_code, 15_000),
    ])
    _assert(exited is None and len(calls) == 2, f'budget guard must stop before C: {len(calls)}')
    _assert(
        res['conclusion'] == '无效'
        and res['tokens_used'] == 42_000
        and 'C' not in res['steps'],
        f'budget guard unexpected result: {res}',
    )

    # 6) Existing files in runs/ -> refuse to start without calling model
    calls, exited, _, _, existing_intact = _run_pilot_with_mock(
        [_ok_resp(bad6_code, 15_000)], precreate_file=True
    )
    _assert(
        exited is not None and len(calls) == 0 and existing_intact is True,
        f'non-empty runs/ must refuse to start: exited={exited}, calls={len(calls)}',
    )

    print(
        '[PASS] run.py pilot scenarios '
        '(3-call support, A too simple, B invalid stops C, unknown usage, <20k stop, non-empty runs/ guard)'
    )


def _real_results() -> dict[str, bytes]:
    """Content of the real runs/ and LOCK, which selftest must not touch."""
    paths = [HERE / 'LOCK', *(HERE / 'runs').glob('*')]
    return {str(p): p.read_bytes() for p in paths if p.is_file()}


def main() -> None:
    before = _real_results()
    test_good_sample()
    test_bad_samples()
    test_module_level_attribution()
    test_helper_function_checks()
    test_extra_rule_variants()
    test_invalid_outputs()
    test_buggy_implementation_fails_func_tests()
    test_prompt_b_c_symmetry()
    test_run_pilot_scenarios()
    _assert(_real_results() == before, 'selftest changed real runs/ or LOCK')
    print('ALL SELFTESTS PASSED')


if __name__ == '__main__':
    try:
        main()
    except AssertionError as exc:
        print(f'[FAIL] {exc}', file=sys.stderr)
        sys.exit(1)
