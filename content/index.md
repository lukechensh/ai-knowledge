---
title: 谁的说法，经得起验证
desc: AI 编程与 Agent 的每条主张，先看别人给了什么证据，再亲手做最小实验。
layout: home
updated: 2026-12-31
---
```sheet
href: papers/skillhone.html
meta: 论文，2026
title: SkillHone
claim: 改进 Agent 技能时，==保留决策历史==比只留最新版本更有效。
bars: 保留历史 64.6, 去掉历史 51.2
doubt: 论文正文没有看到重复实验或误差范围；我们的复现只限试错类任务。
status: 已复现
source: GAIA 得分，来自论文
```

```entries
papers/skillhone.html | SkillHone | 论文，2026 | 改进 Agent 技能时，保留决策历史比只留最新版本更有效。 | bars: 保留历史 64.6, 去掉历史 51.2 / GAIA 得分，论文消融实验 | 已复现
people.html#matt-pocock | 先追问，再动手 | Matt Pocock | 开工前逐轮追问，能减少 Agent 做错方向。 | none: 没有对照数据 | 未验证
guides/rules-to-checks.html | 写规则，还是写检查 | Lauren Tan（poteto） | 把纠正写成检查，比再加一行规则更有效。 | none: 我们试了两轮，没能测出差别 | 未验证
projects.html#skillsbench | SkillsBench | 论文，2026 | 精选技能确实能提高任务通过率。 | bars: 有技能 50.5, 无技能 33.9 / 87 个任务的平均通过率（%） | 未验证
projects.html#orca | Orca | 开源工具，2026 | 每个 Agent 用独立的代码目录，就能并行工作而不互相改坏文件。 | none: 没有对照数据 | 未验证
projects.html#gepa | GEPA | 论文，2025 | 让模型用文字反思失败，比强化学习更省样本。 | text: 有对照 / 平均高 6% / 对比 GRPO，采样次数最多少 35 倍 | 未验证
projects.html#swe-agent | SWE-agent | 论文，2024 | 为模型专门设计操作界面，能提高修代码的成功率。 | text: 仅单项成绩 / 通过率 12.5% / SWE-bench，摘要没有给出对照数字 | 未验证
```
