---
title: Projects
desc: One project per year that has public data and can be reduced to a small test. A first selection, not a full ranking.
layout: fields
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
