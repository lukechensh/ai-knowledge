---
title: Does it hold up?
desc: Claims about AI coding and agents: the evidence others give, then our own smallest test.
layout: home
updated: 2026-12-31
---
```sheet
href: papers/skillhone.html
meta: Paper, 2026
title: SkillHone
claim: When improving an agent skill, ==keeping the decision history== works better than keeping only the latest version.
bars: With history 64.6, No history 51.2
doubt: The paper reports no repeat runs or error range. Our replication covers trial-and-error tasks only.
status: Reproduced
source: GAIA score, from the paper
```

```entries
papers/skillhone.html | SkillHone | Paper, 2026 | Keeping the decision history improves agent skills more than keeping only the latest version. | bars: With history 64.6, No history 51.2 / GAIA score, ablation in the paper | Reproduced
people.html#matt-pocock | Ask first, then build | Matt Pocock | Rounds of questions before starting keep an agent from building the wrong thing. | none: No controlled data | Not tested
guides/rules-to-checks.html | Rule or check? | Lauren Tan (poteto) | Turning a correction into a check works better than adding one more rule. | none: Two rounds of our own showed no measurable difference | Not tested
projects.html#skillsbench | SkillsBench | Paper, 2026 | Curated skills do raise the task pass rate. | bars: With skills 50.5, No skills 33.9 / Mean pass rate over 87 tasks (%) | Not tested
projects.html#orca | Orca | Open-source tool, 2026 | Separate code directories keep parallel agents from overwriting each other. | none: No controlled data | Not tested
projects.html#gepa | GEPA | Paper, 2025 | Letting a model reflect on failures in words needs fewer samples than reinforcement learning. | text: With a control / 6% higher on average / Against GRPO, with up to 35 times fewer rollouts | Not tested
projects.html#swe-agent | SWE-agent | Paper, 2024 | An interface designed for models raises the success rate of fixing code. | text: Single score / 12.5% resolved / SWE-bench; the abstract gives no comparison figure | Not tested
```
