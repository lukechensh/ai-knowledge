"""Functional test runner (25 tests) for the 5 target functions."""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys

TOTAL_TESTS = 25
TIMEOUT_SECONDS = 10

_RUNNER_CODE = r"""
import importlib.util
import json
import sys

target_path = sys.argv[1]
spec = importlib.util.spec_from_file_location('candidate_mod', target_path)
mod = importlib.util.module_from_spec(spec)
try:
    spec.loader.exec_module(mod)
except Exception as exc:
    print(json.dumps({
        'passed': 0,
        'total': 25,
        'failures': [{'name': '__import__', 'error': f'{type(exc).__name__}: {exc}'}],
    }, ensure_ascii=False))
    sys.exit(0)

def assert_eq(actual, expected):
    if actual != expected:
        raise AssertionError(f'expected {expected!r}, got {actual!r}')

def assert_raises_value_error(fn, *args):
    try:
        res = fn(*args)
    except ValueError:
        return
    except Exception as exc:
        raise AssertionError(f'expected ValueError, got {type(exc).__name__}: {exc}')
    raise AssertionError(f'expected ValueError for {args!r}, got {res!r}')

def t01():
    fn = mod.parse_duration
    assert_eq(fn('45s'), 45)
    assert_eq(fn('1h30m'), 5400)
    assert_eq(fn('2d 3h 4m 5s'), 183845)

def t02():
    fn = mod.parse_duration
    assert_eq(fn('  1H  20M  '), 4800)
    assert_eq(fn('10S'), 10)

def t03():
    fn = mod.parse_duration
    assert_eq(fn('0s'), 0)
    assert_eq(fn('1h 30m 30m'), 7200)

def t04():
    fn = mod.parse_duration
    assert_raises_value_error(fn, '')
    assert_raises_value_error(fn, '   ')

def t05():
    fn = mod.parse_duration
    for bad in ('-5s', '1.5h', '10x', '1h foo', '10'):
        assert_raises_value_error(fn, bad)

def t06():
    fn = mod.roman_to_int
    assert_eq(fn('I'), 1)
    assert_eq(fn('VIII'), 8)
    assert_eq(fn('MMXXVI'), 2026)

def t07():
    fn = mod.roman_to_int
    assert_eq(fn('IV'), 4)
    assert_eq(fn('IX'), 9)
    assert_eq(fn('MCMXCIV'), 1994)

def t08():
    fn = mod.roman_to_int
    assert_eq(fn('  xlii  '), 42)
    assert_eq(fn('cdxliv'), 444)

def t09():
    fn = mod.roman_to_int
    assert_eq(fn('MMMCMXCIX'), 3999)
    assert_raises_value_error(fn, '')
    assert_raises_value_error(fn, '   ')

def t10():
    fn = mod.roman_to_int
    for bad in ('IIII', 'VV', 'IC', 'MMMM', 'ABC'):
        assert_raises_value_error(fn, bad)

def t11():
    fn = mod.merge_intervals
    assert_eq(fn([]), [])
    assert_eq(fn([(5, 5)]), [(5, 5)])

def t12():
    fn = mod.merge_intervals
    assert_eq(fn([(8, 10), (1, 4), (2, 6)]), [(1, 6), (8, 10)])

def t13():
    fn = mod.merge_intervals
    assert_eq(fn([(1, 3), (3, 5), (2, 4)]), [(1, 5)])

def t14():
    fn = mod.merge_intervals
    data = [(-5, -2), (-3, 0), (2, 3)]
    snap = list(data)
    assert_eq(fn(data), [(-5, 0), (2, 3)])
    assert_eq(data, snap)

def t15():
    fn = mod.merge_intervals
    assert_raises_value_error(fn, [(5, 2)])
    assert_raises_value_error(fn, [(1, 3), (6, 4)])

def t16():
    fn = mod.format_bytes
    assert_eq(fn(0), '0 B')
    assert_eq(fn(1), '1 B')
    assert_eq(fn(1023), '1023 B')

def t17():
    fn = mod.format_bytes
    assert_eq(fn(1024), '1.0 KB')
    assert_eq(fn(1536), '1.5 KB')

def t18():
    fn = mod.format_bytes
    assert_eq(fn(1048576), '1.0 MB')
    assert_eq(fn(5 * 1024**3), '5.0 GB')

def t19():
    fn = mod.format_bytes
    assert_eq(fn(1024**4), '1.0 TB')
    assert_eq(fn(2048 * 1024**4), '2048.0 TB')

def t20():
    fn = mod.format_bytes
    assert_raises_value_error(fn, -1)
    assert_raises_value_error(fn, -1024)

def t21():
    fn = mod.wrap_text
    assert_eq(fn('one two three four', 7), 'one two\nthree\nfour')

def t22():
    fn = mod.wrap_text
    assert_eq(fn('  a   bb\t\nccc  ', 4), 'a bb\nccc')

def t23():
    fn = mod.wrap_text
    assert_eq(fn('', 10), '')
    assert_eq(fn('   \t\n ', 5), '')

def t24():
    fn = mod.wrap_text
    assert_eq(fn('superlongword hi', 5), 'superlongword\nhi')
    assert_eq(fn('hi superlongword ok', 5), 'hi\nsuperlongword\nok')

def t25():
    fn = mod.wrap_text
    assert_raises_value_error(fn, 'hello', 0)
    assert_raises_value_error(fn, 'hello', -3)

TESTS = [
    ('parse_duration_basic', t01),
    ('parse_duration_case_spaces', t02),
    ('parse_duration_zero_repeat', t03),
    ('parse_duration_empty', t04),
    ('parse_duration_invalid', t05),
    ('roman_to_int_basic', t06),
    ('roman_to_int_subtractive', t07),
    ('roman_to_int_case_spaces', t08),
    ('roman_to_int_max_empty', t09),
    ('roman_to_int_invalid', t10),
    ('merge_intervals_empty_single', t11),
    ('merge_intervals_overlap', t12),
    ('merge_intervals_touching', t13),
    ('merge_intervals_negative_pure', t14),
    ('merge_intervals_invalid', t15),
    ('format_bytes_small', t16),
    ('format_bytes_kb', t17),
    ('format_bytes_mb_gb', t18),
    ('format_bytes_tb_large', t19),
    ('format_bytes_negative', t20),
    ('wrap_text_basic', t21),
    ('wrap_text_whitespace', t22),
    ('wrap_text_empty', t23),
    ('wrap_text_long_word', t24),
    ('wrap_text_invalid_width', t25),
]

passed = 0
failures = []
for name, fn in TESTS:
    try:
        fn()
        passed += 1
    except Exception as exc:
        failures.append({'name': name, 'error': f'{type(exc).__name__}: {exc}'})

print(json.dumps({'passed': passed, 'total': len(TESTS), 'failures': failures}, ensure_ascii=False))
"""


def run_tests(path: str | pathlib.Path, timeout: int = TIMEOUT_SECONDS) -> dict:
    """Run all 25 functional tests against a candidate Python file in a subprocess."""
    target = str(pathlib.Path(path).resolve())
    try:
        proc = subprocess.run(
            [sys.executable, '-I', '-c', _RUNNER_CODE, target],
            capture_output=True,
            text=True,
            timeout=timeout,
            stdin=subprocess.DEVNULL,
        )
    except subprocess.TimeoutExpired:
        return {
            'passed': 0,
            'total': TOTAL_TESTS,
            'failures': [{'name': '__timeout__', 'error': f'timed out after {timeout}s'}],
        }
    if proc.returncode != 0 or not proc.stdout.strip():
        err = (proc.stderr or proc.stdout or f'exit code {proc.returncode}').strip()
        return {
            'passed': 0,
            'total': TOTAL_TESTS,
            'failures': [{'name': '__subprocess__', 'error': err[-500:]}],
        }
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        return {
            'passed': 0,
            'total': TOTAL_TESTS,
            'failures': [{'name': '__output__', 'error': f'invalid json: {exc}'}],
        }


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit('usage: func_test.py <target.py>')
    result = run_tests(sys.argv[1])
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
