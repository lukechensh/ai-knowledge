"""Builds throwaway repositories and checks count.py against known answers."""
import json
import os
import pathlib
import subprocess
import sys
import tempfile

COUNT = pathlib.Path(__file__).with_name('count.py').resolve()
RULE = 'no print calls'


def sh(cwd, *cmd, stdin=''):
    env = {**os.environ, 'GIT_CONFIG_GLOBAL': os.devnull}
    return subprocess.run(cmd, cwd=cwd, input=stdin, text=True,
                          capture_output=True, env=env)


def commit(cwd, name, text):
    with open(pathlib.Path(cwd, name), 'a', encoding='utf-8') as out:
        out.write(text)
    sh(cwd, 'git', 'add', '-A')
    done = sh(cwd, 'git', '-c', 'user.name=t', '-c', 'user.email=t@example.com',
              'commit', '-qm', 'x')
    assert done.returncode == 0, done.stderr


def count(cwd, hits, rule=RULE):
    return sh(cwd, sys.executable, str(COUNT), '--rule-file', 'AGENTS.md',
              '--rule-text', rule, stdin=hits)


def expect(run, want):
    assert run.returncode == 0, run.stderr
    got = json.loads(run.stdout)
    for key, value in want.items():
        assert got[key] == value, (key, got)


with tempfile.TemporaryDirectory() as tmp:
    sh(tmp, 'git', 'init', '-q')
    commit(tmp, 'a.py', 'print(1)\n')
    commit(tmp, 'AGENTS.md', RULE + '\n')
    expect(count(tmp, 'a.py:1\n'), {'before': 1, 'after': 0})
    expect(count(tmp, ''), {'before': 0, 'after': 0})
    commit(tmp, 'a.py', 'print(2)\nprint(3)\n')
    expect(count(tmp, 'a.py:1: x\na.py:2: x\na.py:3\na.py:3\n'),
           {'before': 1, 'after': 2, 'commits_after_rule': 1})
    commit(tmp, 'a.py', 'print(4)\n')
    expect(count(tmp, 'a.py:2\na.py:4\n'),
           {'after': 2, 'commits_after_rule': 2,
            'verdict': '规则写下后仍反复违反，建议写成检查',
            'verdict_en': 'broken repeatedly after the rule was written: '
                          'write a check'})
    with open(pathlib.Path(tmp, 'a.py'), 'a', encoding='utf-8') as f:
        f.write('print(5)\n')
    expect(count(tmp, 'a.py:5\n'), {'uncommitted': 1, 'after': 0})
    assert count(tmp, 'a.py:1\n', 'missing rule').returncode != 0
    assert count(tmp, 'nonsense\n').returncode != 0
    assert count(tmp, 'a.py:99\n').returncode != 0
print('selftest passed')
