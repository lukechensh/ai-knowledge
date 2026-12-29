"""Count violations added before and after a rule was written down.

Run inside a git repository. Reads violations from stdin, one per line,
as path:line (anything after the line number is ignored).

    your-check | python3 count.py --rule-file AGENTS.md --rule-text "..."

It only reads git history and never changes the repository.
"""
import argparse
import json
import re
import subprocess
import sys


def git(*args, ok=(0,)):
    run = subprocess.run(['git', *args], capture_output=True, text=True)
    if run.returncode not in ok:
        sys.exit(f'git {args[0]} failed: {run.stderr.strip()}')
    return run


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rule-file', required=True)
    ap.add_argument('--rule-text', required=True)
    opt = ap.parse_args()

    if git('rev-parse', '--is-shallow-repository').stdout.strip() == 'true':
        sys.exit('shallow clone: run "git fetch --unshallow" first')
    found = git('log', '--reverse', '--format=%H', f'-S{opt.rule_text}',
                '--', opt.rule_file).stdout.split()
    if not found:
        sys.exit('rule text not found in the history of the rule file')
    rule = found[0]

    groups = {'before': [], 'after': [], 'uncommitted': [], 'unknown': []}
    commits = set()
    hits = [line.strip() for line in sys.stdin if line.strip()]
    for hit in dict.fromkeys(hits):
        m = re.match(r'(.+?):(\d+)(?:\D|$)', hit)
        if not m:
            sys.exit(f'not path:line: {hit}')
        path, line = m.groups()
        sha = git('blame', '--porcelain', '-L', f'{line},{line}', '--',
                  path).stdout.split()[0]
        if set(sha) == {'0'}:
            kind = 'uncommitted'
        elif sha != rule and git('merge-base', '--is-ancestor', rule, sha,
                                 ok=(0, 1)).returncode == 0:
            kind = 'after'
            commits.add(sha)
        elif git('merge-base', '--is-ancestor', sha, rule,
                 ok=(0, 1)).returncode == 0:
            kind = 'before'
        else:
            kind = 'unknown'
        groups[kind].append(f'{path}:{line} {sha[:8]}')

    if len(commits) >= 2:
        verdict = ('规则写下后仍反复违反，建议写成检查',
                   'broken repeatedly after the rule was written: write a check')
    elif commits:
        verdict = ('规则写下后只违反过一次，继续观察',
                   'broken in one commit after the rule was written: keep watching')
    else:
        verdict = ('没有查到规则写下后的违规，暂时不必写检查',
                   'no violation found after the rule was written: no check needed for now')
    print(json.dumps({
        'rule_commit': rule[:8],
        'rule_date': git('show', '-s', '--format=%cs', rule).stdout.strip(),
        **{k: len(v) for k, v in groups.items()},
        'commits_after_rule': len(commits),
        'verdict': verdict[0],
        'verdict_en': verdict[1],
        'details': groups,
    }, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
