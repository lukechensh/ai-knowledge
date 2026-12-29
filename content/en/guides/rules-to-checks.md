---
title: Correcting an agent: write a rule, or write a check
desc: If a script can judge it, a check is the safer choice. Whether it works better, our two rounds could not show.
layout: article
status: Not tested
updated: 2026-12-29
source: https://ai.engineer/code/2026/talks/lauren-tan
sourceLabel: Talk by Lauren Tan, 2026-11-11
---

## In short

> When the same mistake happens a second time and a script can tell right from wrong, write a check. Put everything else in the rules document first.

This is our summary of the talk, and it is **not yet backed by an experiment**. Our two small rounds could not show a difference between rules and checks. With the prompts below you can look into it in your own repository.

## The problem

You corrected the agent and wrote the requirement into `AGENTS.md`. A few days later it makes the same mistake. You have two options:

- **Add one more rule**: It takes a minute, but someone has to check every time whether the agent followed it.
- **Write a check**: It takes time to write and maintain, but it runs on every commit and blocks violations.

This page helps you decide when the second one is worth it.

## How it works

Lauren Tan gives two reasons:

- **Code is one of the largest inputs an agent gets.** A workaround in the repository looks like a convention, and the next agent is likely to copy it.
- **A check can be repeated.** A rules document works only if the model reads and follows it. A check does not go through the model, so the same code always gives the same result.

She suggests this order:

```steps
Block new ones | Write the check first so no new violations get in
Clean up | Then fix the old code so it is not copied
Verify | Run it and confirm that it works
Then automate | Scale up only when the first three are reliable
```

**Her example**: An Electron app has an interface part and a main process. Agents often imported main-process code into the interface and made it stutter. Her team put the two parts in two top-level directories and used checks to forbid imports between them.

The simplest version is a single command. If it prints anything, fail the commit. Replace the directory names with yours:

`grep -rnE "from ['\"].*electron-main" src/electron-renderer`

It only finds imports with `from` on the same line. A real project should use an existing linter or dependency analyzer.

## What belongs in a check

```arms
Write a check | Right and wrong are clear, such as a forbidden import; It has happened more than once; Mistakes are costly, such as leaking a key; The error message can say how to fix it
Keep it in the rules document | It needs judgment, such as whether a name fits; It has happened only once; There are many exceptions, so the check would often be wrong; The convention is still changing
```

Both columns are our summary, not her words. Checks have a cost too: when false alarms pile up, people start to work around them.

## What she said

These are our paraphrases of the captions on the official page. Times refer to the live recording of the conference. Search for a time on the [official page](https://ai.engineer/code/2026/talks/lauren-tan) to find it.

| Time | Point | Kind |
|---|---|---|
| 1:04:37 | When correcting an agent, prefer a deterministic check to one more rule | Practice, not tested |
| 1:07:57 | Two top-level directories and lint rules forbid imports between interface and main process | Example from her team |
| 1:16:45 | Block new violations with lint first, then clean up old code | Opinion |
| 1:17:01 | If everyday coding produces slop, automating it only produces more slop | Opinion |

The talk gives no controlled data. The merge counts and revert rate she mentions are self-reported by the team and do not show that this practice caused them.

## Our test

**Question**: Starting from the same draft, does fixing the violations listed by a script give cleaner code than asking the agent to review the draft against the rules itself?

We asked Gemini to write 5 small functions while following 12 rules, and a script did the scoring. Round 1 gave only the rules. Round 2 added old code that broke the rules everywhere. If the first draft had fewer than 6 violations we stopped, because there would be too few mistakes to compare.

| Item | Round 1 | Round 2 |
|---|---|---|
| Violations in the draft | 0 / 60 cells | 0 / 60 cells |
| Functional tests | 25 / 25 | 25 / 25 |
| Usage | 19463 tokens | 22570 tokens |

Neither draft broke a rule, so **the two groups were never run, and we cannot say which approach works better**.

In round 2 the old code broke every rule at least 3 times, and the model still followed the rules. This suggests that written rules may be enough when the task is small and the rules are in plain view. But it was one model and one run per case, so it does not carry over to a large, long-lived repository.

Raw records (in Chinese): [round 1](https://github.com/lukechensh/ai-knowledge/tree/main/experiments/rule-vs-check), [round 2](https://github.com/lukechensh/ai-knowledge/tree/main/experiments/rule-vs-check-2).

## Test it yourself

**First, check what she said.** Any free web AI will do. Open the [official page](https://ai.engineer/code/2026/talks/lauren-tan), copy the captions from 1:04:27 to 1:04:51 and from 1:16:35 to 1:17:10, and paste them at the end of the prompt. A link alone is not enough, because the AI may answer without opening it.

```prompt
Check the quotes | Chinese version tested on DeepSeek web, 2026-12-29; English version not tested; free
Answer only from the captions I paste at the end. Do not use other sources and do not guess.

Judge each of these three statements:
1. When correcting an agent, she suggests preferring a deterministic check to adding one more rule.
2. She suggests blocking new bad patterns with a lint rule first, then cleaning up old ones.
3. She proved with a controlled experiment that checks work better than rules.

Answer each on one line in this format: number, supported or not supported, exact English quote.
If the captions contain no matching sentence, write "not found". Do not fill it in.

Captions:
```

Expected result: the first two are supported and the third is not. The third is false on purpose. If the AI says it is supported, do not trust this check.

**Second, look at your own repository.** This is the most useful step. If the same mistake shows up in two or more commits after the rule was written, the rule alone was not enough. Codex, Gemini, Claude and DeepSeek all use the same prompt: open the agent in the repository directory and paste it. Replace the rule in the first line with your own.

```prompt
Find violations added after the rule | Not tested with any agent; the counting script is tested; usage not measured
Rule to check: <paste one rule from AGENTS.md or CLAUDE.md that a script can judge>

Task: find out whether code that breaks this rule was added to the repository after the rule was written.
Only read the repository. Do not change or commit any file. Put temporary files in the system temp directory.

Steps:
1. Find the file that contains the rule and note a short piece of its text that identifies it.
2. Write a check script that prints one "path:line" per violation. Prefer grep or a linter the repository already has.
3. Prove with one compliant and one violating piece of code that the script can tell them apart. If it cannot, stop and tell me why.
4. Download the counting script, read it first and confirm that it only reads git history:
   https://raw.githubusercontent.com/lukechensh/ai-knowledge/main/experiments/rule-history/count.py
5. Run in the repository root:
   <check command> | python3 <path to counting script> --rule-file <rule file> --rule-text "<piece of the rule>"

Take the result only from verdict_en in the script's output. Do not change the conclusion.
Then tell me: the date the rule was written, violations before and after it, how many commits were involved, verdict_en, and what your check may have missed.
If the task needs many files or repeated retries, stop and ask me first.
```

| Result | What it means | What to do |
|---|---|---|
| Violations in 2 or more commits after the rule | The written rule did not stop them | Add the script from step 2 to your commit checks |
| Violations in only 1 commit | It may be chance | Keep watching |
| None after the rule | No violation was found | No check needed for now |

The limit of 2 is ours, not a research result. The count covers only code still in the repository, so violations already fixed are missed, and old code that was moved or reformatted counts as new.

**Third, recheck our experiment.** This calls no model. It only reruns the scoring scripts and needs Python 3.10 or later. Run it in a terminal or hand it to an agent.

```prompt
Recheck the scoring of both rounds | Commands tested; no model is called
git clone --depth 1 https://github.com/lukechensh/ai-knowledge.git
cd ai-knowledge/experiments/rule-vs-check-2
python3 selftest.py
python3 check.py runs/A_code.py
python3 func_test.py runs/A_code.py
cd ../rule-vs-check
python3 selftest.py
python3 check.py runs/A_code.py
python3 func_test.py runs/A_code.py
```

Expected result: `violation_count` is 0 and `passed` is 25 in both rounds.

## When it does not apply

- **One-off scripts and prototypes**: Writing the check may take longer than fixing the mistake.
- **Architecture and design choices**: A script can check form, not whether a design makes sense.
- **Whether a feature works**: Passing the check does not mean the feature is correct. You still have to run it.
- **Nobody handles false alarms**: The check will be switched off or worked around, so it is better not to write it yet.
