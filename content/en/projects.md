---
title: Projects
desc: Notable projects and tools that can be reduced to a small test. A first selection, not a full ranking.
layout: fields
updated: 2026-12-31
---
<h2 id="swe-agent" data-status="Not tested">2024 · SWE-agent</h2>

**Claim**: Language models are a new kind of software user and need an interface designed for them.

**How it works**: An ordinary command line can print too much and says little when an edit goes wrong. SWE-agent gives the model its own commands to view, search and edit code, so every step returns short, clear feedback. The model stays the same. What changes is what it can see and do.

**Evidence**: The paper reports a 12.5% single-attempt resolve rate on SWE-bench and 87.7% on HumanEvalFix.

**Smallest test (not run yet)**: Have one model fix the same set of small bugs, once with an ordinary command line and once with edit commands that show line numbers and check syntax. Compare fixes and number of calls.

**Sources**: [Paper](https://arxiv.org/abs/2405.15793) · [Code](https://github.com/SWE-agent/SWE-agent)

<h2 id="gepa" data-status="Not tested">2025 · GEPA</h2>

**Claim**: A model that reads its own run, explains the failure in words and then edits the prompt can beat reinforcement learning.

**How it works**: Reinforcement learning usually gets only a score and does not know what went wrong. Written reflection keeps the specific reason, so each attempt carries more information. GEPA also keeps several versions with different strengths and merges what they learned.

**Evidence**: Across 6 tasks the paper beats GRPO by 6% on average and by up to 20%, with up to 35 times fewer rollouts.

**Smallest test (not run yet)**: With the same number of attempts, let one group see only the score and the other see how the attempt failed. Compare the resulting prompts on new questions.

**Sources**: [Paper](https://arxiv.org/abs/2507.19457) · [Code](https://github.com/gepa-ai/gepa)

<h2 id="skillsbench" data-status="Not tested">2026 · SkillsBench</h2>

**Claim**: To know whether a skill helps, compare runs with and without it on the same tasks.

**How it works**: A skill hands the model an expert's steps, so it explores less on its own. Too much content takes up context and blurs what matters, so more is not better.

**Evidence**: Over 87 tasks and 18 combinations of model and tool, the mean pass rate rose from 33.9% to 50.5%. Focused skills with at most three modules did better than larger or exhaustive ones.

```bars
Mean pass rate (%)
With skills | 50.5 | main
No skills | 33.9
```

**Smallest test (not run yet)**: Run one task three ways: no skill, a focused skill and a long skill. Compare pass rate and token usage.

**Sources**: [Paper](https://arxiv.org/abs/2602.12670)

<h2 id="orca" data-status="Not tested">2026 · Orca</h2>

**Claim**: Give each coding agent its own copy of the code, and several tasks can run at once without damaging each other's files.

**How it works**: Orca is an open-source workspace for command-line agents such as Claude Code and Codex. It uses Git's built-in worktree feature to give each task its own directory and branch. For a large task, one agent can split the work, start other agents and collect their results.

```steps
Create | Each task gets its own branch and files
Work | Each agent edits only its own directory
Review | Check each set of changes and send back fixes
Merge | Edits to the same place still conflict
```

**Evidence**: The official docs explain how the isolation works. The README and three docs pages we read give no controlled data showing that parallel work is faster or better.

**Smallest test**: We used the Git commands below to check where the isolation ends. We did not test Orca itself or how efficient the agents are. Files in the three directories did not affect each other. Files ignored by Git, such as `.env`, were not carried over. When both sides changed the same line, the merge still conflicted.

So before splitting work, check that the tasks do not edit the same code. List missing local settings in Orca's `.worktreeinclude`, and they are copied when the directory is created. On one computer, a new directory does not separate ports or databases either. Set those up yourself.

```prompt
Check what separate directories isolate | Tested on macOS, run in a terminal, no model calls
cd "$(mktemp -d)" && git init -q -b main app && cd app
git config user.name test && git config user.email test@example.com
echo ".env" > .gitignore; echo "KEY=demo" > .env; echo "red" > color.txt
git add . && git commit -qm init
git worktree add -q ../w1 -b w1 && git worktree add -q ../w2 -b w2
echo "blue" > ../w1/color.txt; echo "green" > ../w2/color.txt
echo "1. Contents of the three directories, expect red blue green"; cat color.txt ../w1/color.txt ../w2/color.txt
echo "2. Look for .env, expect a missing file error"; ls ../w1/.env
git -C ../w1 commit -qam w1; git -C ../w2 commit -qam w2
echo "3. Merge both branches, expect CONFLICT"; git merge -q w1; git merge w2
```

**Sources**: [Website](https://orca.dev) · [Code](https://github.com/stablyai/orca) · [Worktrees](https://orca.dev/docs/model/worktrees) · [Orchestration](https://orca.dev/docs/cli/orchestration) · [Ways to run](https://orca.dev/docs/ways-to-run)
