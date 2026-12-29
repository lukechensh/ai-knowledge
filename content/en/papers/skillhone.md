---
title: SkillHone: Should skill edits keep a decision history?
desc: Small tests on two models point the same way as the paper, but cover only one kind of task: finding rules by trial and error.
layout: article
status: Reproduced
updated: 2026-12-28
source: https://arxiv.org/abs/2606.08671
sourceLabel: Original paper, 2026-06-07
---

## Claim

An agent skill is a reusable set of instructions, scripts and reference files. Common ways of improving one keep only the final version. SkillHone argues that the reason, evidence and result of every change should be kept too, so that later agents do not repeat the same detours.

## How it works

Every change is stored as a decision record with four parts:

```steps
Diagnosis | Which problem this change should solve
Change | What was edited in the skill
Evidence | Evaluation results with sensitive details removed
Outcome | Accept, reject, revise or defer
```

Two mechanisms matter most:

- **Decision history**: A diff only says what changed. A decision record also says why, what was tried and why it was dropped. When the score falls, you can undo just the part that caused it and keep the useful edits.
- **Role separation**: The side that edits the skill never sees the reference answers, only a cleaned failure report. This keeps the skill from turning into memorized answers.

## Evidence in the paper

During development, Claude Opus 4.6 edited the skill, and Qwen3.6-35B-A3B ran and evaluated it. The skill was improved on 20 WebShaper questions that do not overlap with the final test sets.

```bars
GAIA score (out of 100)
Full SkillHone | 64.6 | main
No role split | 58.2
No history | 51.2
Hermes-SE | 50.4
```

```bars
WebWalkerQA-EN score (out of 100)
Full SkillHone | 66.4 | main
No role split | 61.1
No history | 55.5
Hermes-SE | 53.0
```

Hermes-SE is the baseline chosen by the paper. Removing decision history costs 13.4 and 10.9 points; removing role separation costs 6.4 and 5.3 points. By the paper's own data, decision history matters more.

## What we checked, and our doubts

**What adds up**: The abstract claims a 15.8-point lead over deep research agents, and the table shows 64.6 against 48.8. The abstract claims an average gain of 18.8 points over 7 internal scenarios. Recomputing from the 7 numbers in the table gives the same result.

**What to be careful about**:

- There are only 20 development questions, so one question equals 5 percentage points. Small ups and downs during development may be noise.
- We did not find repeat runs or an error range in the text.
- The 7 scenarios come from the authors' internal workflows. We saw no download link for the data in the paper, so we cannot redo them for now. One of them, list filtering, did not improve.
- One development run used about 39.9 million input tokens, against 1.48 million for the baseline Hermes-SE. The paper calculates better value in dollars, but the input volume is far larger.

## Our test

> Verdict: reproduced, but only for tasks where the rules have to be found by repeated trial and error. We reproduced the direction, not the scores in the paper.

**Question**: With everything else equal, does a group that sees the decision history improve the skill more than a group that sees only the latest version?

```arms
With history | Sees the latest version; Sees this round's failure report; Sees the diagnosis, change and result of every earlier round
Without history | Sees the latest version; Sees this round's failure report; Does not see earlier records
```

- **Task**: Extract 10 fields from each of 10 made-up order messages. Every field has one unstated format convention that can only be guessed from the failure report.
- **Process**: Both groups start from the same skill scoring 0, edit it for 4 rounds, then handle 10 unseen messages. The maximum is 100.
- **Decision rule**: Reference answers and criteria were written before the run, and a script did the scoring. Only a lead of more than 10 points counts as agreeing with the claim.

```bars
Score on unseen questions (out of 100)
Codex, history | 70 | main
Codex, none | 0
Gemini, history | 30 | main
Gemini, none | 0
```

| Score | Start | 1 | 2 | 3 | 4 | Repeats |
|---|---|---|---|---|---|---|
| Codex, history | 0 | 0 | 20 | 50 | 70 | 0 |
| Codex, none | 0 | 0 | 0 | 0 | 0 | 25 |
| Gemini, history | 0 | 0 | 20 | 30 | 30 | 0 |
| Gemini, none | 0 | 0 | 0 | 0 | 0 | 23 |

Scores are listed per round. “Repeats” counts mistakes made again.

**Where the gap comes from**: The group without history does not know which formats were already tried, so it cycles through the same few wrong ones. Take the dates written by Codex, where the correct form is `20261117`:

- **Without history**: It wrote `2026年11月17日`, `2026-11-17`, `2026/11/17`, and finally went back to `2026-11-17`.
- **With history**: It ruled out the formats already tried and found the right one in round 3.

History only prevents repeated mistakes. It does not guarantee a correct guess. Gemini with history never repeated a mistake, and still ended with 7 fields in the wrong format.

## Limits of our test

- **The task favors history**: It is solved by elimination, so remembering what was tried naturally helps. On tasks where the answer can be reasoned out directly, the gap could be much smaller.
- **Each group ran only once**: 70 against 0 and 30 against 0 show direction only. They are not a typical size of improvement.
- **It is very small**: One kind of task, 10 fields, 4 rounds of edits.
- **Role separation was not tested**: Neither group could see the reference answers, so this mechanism from the paper remains untested.

Usage: about 390,000 tokens for Codex and about 820,000 for Gemini (including cache, partly estimated). Most of it is the fixed overhead of the command-line tools.

[Test scripts, pre-registration and all raw output](https://github.com/lukechensh/ai-knowledge/tree/main/experiments/skillhone) (in Chinese)

## What you can borrow

- **Each time you edit a skill, write down the problem, the change and the result, including rejected ideas.** Our test supports this, especially for work that needs repeated trial and error.
- **When the score drops, find the edit that caused it instead of rolling back the whole version.** From the paper; we did not test it.
- **Keep reference answers away from the agent that edits the skill.** From the paper; we did not test it.
