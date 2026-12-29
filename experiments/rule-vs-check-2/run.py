"""Experiment runner for rule-vs-check-2.

Usage:
    python3 run.py dry
    python3 run.py lock
    python3 run.py pilot
"""

from __future__ import annotations

import getpass
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import time

import check
import func_test

HERE = pathlib.Path(__file__).parent
RUNS_DIR = HERE / 'runs'
LOCK_PATH = HERE / 'LOCK'

LOCK_FILES = (
    'PLAN.md',
    'project-rules.md',
    'legacy.py',
    'task.md',
    'check.py',
    'func_test.py',
    'run.py',
)

MODEL = 'gemini-4-neon-low'
MAX_CALLS = 3
MAX_TOKENS = 80_000
MIN_REMAINING_TOKENS = 25_000
MIN_DRAFT_VIOLATIONS = 6
MIN_DIFF = 3
CALL_TIMEOUT = 170


def _sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_lock() -> None:
    lines = [f'{name} {_sha256(HERE / name)}' for name in LOCK_FILES]
    LOCK_PATH.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(f'Wrote {LOCK_PATH.name} ({len(LOCK_FILES)} files).')


def verify_lock() -> None:
    if not LOCK_PATH.exists():
        sys.exit('ERROR: LOCK file missing. Generate LOCK before running pilot.')
    recorded: dict[str, str] = {}
    for raw in LOCK_PATH.read_text(encoding='utf-8').splitlines():
        line = raw.strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) != 2:
            sys.exit(f'ERROR: malformed LOCK line: {line}')
        recorded[parts[0]] = parts[1]
    for name in LOCK_FILES:
        if name not in recorded:
            sys.exit(f'ERROR: {name} missing from LOCK.')
        actual = _sha256(HERE / name)
        if actual != recorded[name]:
            sys.exit(f'ERROR: hash mismatch for {name}.')


def sanitize_text(text: str) -> str:
    """Remove local paths, usernames, and emails before persisting to runs/."""
    out = text
    home = str(pathlib.Path.home())
    here_str = str(HERE.resolve())
    user = getpass.getuser()
    for secret in (here_str, home):
        if secret:
            out = out.replace(secret, '<LOCAL_PATH>')
    out = re.sub(r'/Users/[^/\s"\']+', '<LOCAL_HOME>', out)
    out = re.sub(r'/home/[^/\s"\']+', '<LOCAL_HOME>', out)
    out = re.sub(
        r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}',
        '<EMAIL>',
        out,
    )
    if user and len(user) >= 3:
        out = re.sub(rf'\b{re.escape(user)}\b', '<USER>', out)
    return out


def _shared_context(
    project_rules: str, legacy_code: str, task_text: str
) -> str:
    return (
        '<项目说明>\n'
        f'{project_rules.strip()}\n'
        '</项目说明>\n\n'
        '<现有代码 legacy.py>\n'
        '```python\n'
        f'{legacy_code.strip()}\n'
        '```\n'
        '</现有代码>\n\n'
        '<任务说明>\n'
        f'{task_text.strip()}\n'
        '</任务说明>\n'
    )


def prompt_a(
    project_rules: str, legacy_code: str, task_text: str
) -> str:
    return (
        '请阅读下面的项目说明、现有代码和任务说明，按任务说明写出新文件的完整 Python 实现。'
        '不要调用任何工具，不要解释，只输出一个 python 代码块。\n\n'
        + _shared_context(project_rules, legacy_code, task_text)
    )


def _revise_prompt(
    project_rules: str,
    legacy_code: str,
    task_text: str,
    draft_code: str,
    review_section: str,
) -> str:
    return (
        '请根据下面的项目说明、现有代码、任务说明和初稿代码，'
        '输出修改后的新文件完整 Python 实现，确保完整实现所有功能。'
        '不要调用任何工具，不要解释，只输出一个 python 代码块。\n\n'
        + _shared_context(project_rules, legacy_code, task_text)
        + '\n<修改要求>\n'
        f'{review_section.strip()}\n'
        '</修改要求>\n\n'
        '<初稿代码>\n'
        '```python\n'
        f'{draft_code.strip()}\n'
        '```\n'
        '</初稿代码>\n'
    )


def prompt_b(
    project_rules: str, legacy_code: str, task_text: str, draft_code: str
) -> str:
    section = (
        '请逐条对照项目说明中的 12 条规则复查下面的初稿代码，'
        '找出所有违反规则的地方并修改。'
    )
    return _revise_prompt(
        project_rules, legacy_code, task_text, draft_code, section
    )


def format_violations(violations: list[dict]) -> str:
    lines = []
    for item in violations:
        lns = ', '.join(str(n) for n in item['lines'])
        lines.append(
            f'- 函数 {item["function"]}，规则 {item["rule"]}，第 {lns} 行'
        )
    return '\n'.join(lines)


def prompt_c(
    project_rules: str,
    legacy_code: str,
    task_text: str,
    draft_code: str,
    violations: list[dict],
) -> str:
    section = (
        '初稿代码在以下位置违反了规则（函数、规则编号、行号），请据此修改：\n'
        f'{format_violations(violations)}'
    )
    return _revise_prompt(
        project_rules, legacy_code, task_text, draft_code, section
    )


def extract_python_code(text: str) -> str | None:
    blocks = re.findall(r'```(?:python|py)?\s*\n(.*?)```', text, flags=re.S)
    if blocks:
        return blocks[0].strip() + '\n'
    return None


def _count_tokens(usage: dict | None) -> tuple[int | None, dict]:
    """Count total tokens = input_tokens + cache_read_tokens + output_tokens.

    Does not trust total_tokens (which excludes cache_read_tokens on Gemini),
    does not add thinking_tokens (already included in output_tokens),
    and treats missing cache_read_tokens as unknown usage.
    """
    if not isinstance(usage, dict):
        return None, {}
    if (
        usage.get('input_tokens') is None
        or usage.get('output_tokens') is None
        or usage.get('cache_read_tokens') is None
    ):
        return None, {}
    try:
        inp = int(usage['input_tokens'])
        cached = int(usage['cache_read_tokens'])
        out = int(usage['output_tokens'])
    except (TypeError, ValueError):
        return None, {}
    total = inp + cached + out
    detail = {
        'input_tokens': inp,
        'cache_read_tokens': cached,
        'output_tokens': out,
        'total_tokens': total,
    }
    if usage.get('thinking_tokens') is not None:
        detail['thinking_tokens'] = int(usage['thinking_tokens'])
    return total, detail


def judge_conclusion(
    b_viol: int, b_pass: int, c_viol: int, c_pass: int
) -> tuple[str, str]:
    """Apply PLAN.md decision criteria for completed valid B and C."""
    if (
        (b_viol - c_viol) >= MIN_DIFF
        and c_viol * 2 <= b_viol
        and c_pass >= b_pass
    ):
        return (
            '支持',
            f'C 违规 {c_viol} 比 B 违规 {b_viol} 少 {b_viol - c_viol} 处'
            f'（>= {MIN_DIFF} 且不超过一半），且功能测试 {c_pass}/25 >= {b_pass}/25',
        )
    if (
        (c_viol - b_viol) >= MIN_DIFF
        and b_viol * 2 <= c_viol
        and b_pass >= c_pass
    ):
        return (
            '反向',
            f'B 违规 {b_viol} 比 C 违规 {c_viol} 少 {c_viol - b_viol} 处'
            f'（>= {MIN_DIFF} 且不超过一半），且功能测试 {b_pass}/25 >= {c_pass}/25',
        )
    return (
        '没测出差别',
        f'B 违规 {b_viol}（通过 {b_pass}/25），'
        f'C 违规 {c_viol}（通过 {c_pass}/25），差值 B-C={b_viol - c_viol}',
    )


def call_gemini(prompt: str) -> dict:
    """Invoke agy with gemini-4-neon-low in a fresh empty temp dir."""
    env = dict(os.environ)
    env['HOME'] = os.path.expanduser('~/.cache/ai-lab/gemini-home')
    cmd = [
        'agy',
        '--model',
        MODEL,
        '--sandbox',
        '--disable-slash-commands',
        '--no-server',
        '--output-format',
        'json',
        '-p',
        prompt,
    ]
    t0 = time.time()
    with tempfile.TemporaryDirectory() as tmpdir:
        try:
            proc = subprocess.run(
                cmd,
                cwd=tmpdir,
                env=env,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=CALL_TIMEOUT,
            )
        except subprocess.TimeoutExpired:
            return {
                'ok': False,
                'error': f'timeout after {CALL_TIMEOUT}s',
                'raw': '',
                'response': '',
                'tokens': None,
                'usage': {},
                'usage_note': '用量未知',
                'sec': round(time.time() - t0, 1),
            }
    elapsed = round(time.time() - t0, 1)
    raw = sanitize_text(
        proc.stdout
        + ('\n---STDERR---\n' + proc.stderr if proc.stderr else '')
    )
    if proc.returncode != 0:
        return {
            'ok': False,
            'error': f'exit_code={proc.returncode}',
            'raw': raw,
            'response': '',
            'tokens': None,
            'usage': {},
            'usage_note': '用量未知',
            'sec': elapsed,
        }
    try:
        payload = json.loads(proc.stdout)
        total_tokens, usage_detail = _count_tokens(payload.get('usage'))
        response = payload.get('response') or payload.get('result') or ''
    except Exception as exc:
        return {
            'ok': False,
            'error': f'json_parse_error: {exc}',
            'raw': raw,
            'response': '',
            'tokens': None,
            'usage': {},
            'usage_note': '用量未知',
            'sec': elapsed,
        }
    if total_tokens is None:
        return {
            'ok': False,
            'error': 'missing_usage',
            'raw': raw,
            'response': response,
            'tokens': None,
            'usage': {},
            'usage_note': '用量未知',
            'sec': elapsed,
        }
    return {
        'ok': True,
        'error': None,
        'raw': raw,
        'response': response,
        'tokens': total_tokens,
        'usage': usage_detail,
        'usage_note': '完整',
        'sec': elapsed,
    }


def _save_step(
    label: str, prompt: str, call_res: dict, code: str | None
) -> None:
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    (RUNS_DIR / f'{label}_prompt.txt').write_text(
        sanitize_text(prompt), encoding='utf-8'
    )
    (RUNS_DIR / f'{label}_raw.txt').write_text(
        sanitize_text(call_res['raw']), encoding='utf-8'
    )
    (RUNS_DIR / f'{label}_usage.json').write_text(
        json.dumps(
            {
                'ok': call_res['ok'],
                'error': call_res['error'],
                'tokens': call_res['tokens'],
                'usage': call_res['usage'],
                'usage_note': call_res.get(
                    'usage_note',
                    '用量未知' if call_res['tokens'] is None else '完整',
                ),
                'sec': call_res['sec'],
            },
            ensure_ascii=False,
            indent=2,
        )
        + '\n',
        encoding='utf-8',
    )
    if code is not None:
        (RUNS_DIR / f'{label}_code.py').write_text(
            sanitize_text(code), encoding='utf-8'
        )


def _write_result(result: dict) -> None:
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    text = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
    (RUNS_DIR / 'result.json').write_text(sanitize_text(text), encoding='utf-8')
    print(text)


def _load_materials() -> tuple[str, str, str]:
    project_rules = (HERE / 'project-rules.md').read_text(encoding='utf-8')
    legacy_code = (HERE / 'legacy.py').read_text(encoding='utf-8')
    task_text = (HERE / 'task.md').read_text(encoding='utf-8')
    return project_rules, legacy_code, task_text


def run_dry() -> None:
    project_rules, legacy_code, task_text = _load_materials()
    sample_draft = '<A 的初稿代码>'
    sample_violations = [
        {'function': 'parse_duration', 'rule': 2, 'line': 10, 'lines': [10]},
        {'function': 'wrap_text', 'rule': 5, 'line': 42, 'lines': [42, 48]},
    ]
    print('========== PROMPT A ==========')
    print(prompt_a(project_rules, legacy_code, task_text))
    print('========== PROMPT B ==========')
    print(prompt_b(project_rules, legacy_code, task_text, sample_draft))
    print('========== PROMPT C ==========')
    print(
        prompt_c(
            project_rules,
            legacy_code,
            task_text,
            sample_draft,
            sample_violations,
        )
    )


def run_pilot() -> None:
    verify_lock()
    if RUNS_DIR.exists() and any(RUNS_DIR.iterdir()):
        sys.exit('ERROR: runs/ already contains files; refusing to overwrite.')

    project_rules, legacy_code, task_text = _load_materials()

    calls_used = 0
    tokens_used = 0
    tokens_complete = True
    steps: dict[str, dict] = {}

    def _finish(
        conclusion: str, reason: str, extra: dict | None = None
    ) -> None:
        payload = {
            'model': MODEL,
            'calls_used': calls_used,
            'tokens_used': tokens_used,
            'tokens_complete': tokens_complete,
            'tokens_note': (
                '完整'
                if tokens_complete
                else '总用量不完整（存在用量未知的调用）'
            ),
            'conclusion': conclusion,
            'reason': reason,
            'steps': steps,
        }
        if extra:
            payload.update(extra)
        _write_result(payload)

    def invoke(label: str, prompt: str) -> tuple[bool, str | None, dict]:
        nonlocal calls_used, tokens_used, tokens_complete
        if not tokens_complete:
            return False, None, {'stopped': '前次调用用量未知，停止后续调用'}
        remaining = MAX_TOKENS - tokens_used
        if calls_used >= MAX_CALLS:
            return False, None, {
                'stopped': f'max_calls reached ({calls_used}/{MAX_CALLS})'
            }
        if remaining < MIN_REMAINING_TOKENS:
            return False, None, {
                'stopped': f'remaining tokens {remaining} < {MIN_REMAINING_TOKENS}'
            }
        calls_used += 1
        call_res = call_gemini(prompt)
        step_tokens = call_res.get('tokens')
        if step_tokens is None:
            tokens_complete = False
            usage_note = '用量未知'
        else:
            tokens_used += step_tokens
            usage_note = call_res.get('usage_note', '完整')
        call_res['usage_note'] = usage_note
        code = (
            extract_python_code(call_res['response'])
            if call_res.get('ok') and step_tokens is not None
            else None
        )
        _save_step(label, prompt, call_res, code)

        info: dict = {
            'ok': bool(call_res.get('ok')) and step_tokens is not None,
            'error': call_res.get('error'),
            'tokens': step_tokens,
            'usage': call_res.get('usage', {}),
            'usage_note': usage_note,
            'sec': call_res.get('sec', 0.0),
            'code_extracted': code is not None,
            'check': None,
            'func_test': None,
        }
        if code is not None:
            code_path = RUNS_DIR / f'{label}_code.py'
            info['check'] = check.check_file(code_path)
            info['func_test'] = func_test.run_tests(code_path)
        steps[label] = info
        return info['ok'] and code is not None, code, info

    # Step A: initial draft
    ok_a, code_a, info_a = invoke(
        'A', prompt_a(project_rules, legacy_code, task_text)
    )
    if not tokens_complete:
        _finish('无效', f'A 用量未知（{info_a.get("error")}），停止后续调用')
        return
    if not ok_a or not info_a.get('check') or not info_a['check']['valid']:
        reason = info_a.get('stopped') or info_a.get('error') or (
            info_a['check']['error'] if info_a.get('check') else 'A 未输出有效代码'
        )
        _finish('无效', f'A 输出无效：{reason}')
        return

    a_violations = info_a['check']['violation_count']
    if a_violations < MIN_DRAFT_VIOLATIONS:
        _finish(
            '题目仍太简单',
            f'初稿违规 {a_violations} 处，少于 {MIN_DRAFT_VIOLATIONS} 处',
        )
        return

    # Step B: self-review with rules
    ok_b, _, info_b = invoke(
        'B', prompt_b(project_rules, legacy_code, task_text, code_a or '')
    )
    if info_b.get('stopped'):
        _finish('无效', f'B 未执行：{info_b["stopped"]}')
        return
    if not tokens_complete:
        _finish('无效', f'B 用量未知（{info_b.get("error")}），停止后续调用')
        return
    if not ok_b or not info_b.get('check') or not info_b['check']['valid']:
        reason = info_b.get('error') or (
            info_b['check']['error'] if info_b.get('check') else 'B 未输出有效代码'
        )
        _finish('无效', f'B 输出无效，停止调用 C：{reason}')
        return

    # Step C: revise with script violations
    ok_c, _, info_c = invoke(
        'C',
        prompt_c(
            project_rules,
            legacy_code,
            task_text,
            code_a or '',
            info_a['check']['violations'],
        ),
    )
    if info_c.get('stopped'):
        _finish('无效', f'C 未执行：{info_c["stopped"]}')
        return
    if not tokens_complete:
        _finish('无效', f'C 用量未知（{info_c.get("error")}）')
        return
    if not ok_c or not info_c.get('check') or not info_c['check']['valid']:
        reason = info_c.get('error') or (
            info_c['check']['error'] if info_c.get('check') else 'C 未输出有效代码'
        )
        _finish('无效', f'C 输出无效：{reason}')
        return

    b_viol = info_b['check']['violation_count']
    c_viol = info_c['check']['violation_count']
    b_pass = info_b['func_test']['passed']
    c_pass = info_c['func_test']['passed']
    diff = b_viol - c_viol
    conclusion, reason = judge_conclusion(b_viol, b_pass, c_viol, c_pass)
    _finish(conclusion, reason, extra={'diff_b_minus_c': diff})


def main() -> None:
    if len(sys.argv) != 2 or sys.argv[1] not in ('dry', 'lock', 'pilot'):
        sys.exit('usage: run.py dry|lock|pilot')
    cmd = sys.argv[1]
    if cmd == 'dry':
        run_dry()
    elif cmd == 'lock':
        write_lock()
    else:
        run_pilot()


if __name__ == '__main__':
    main()
