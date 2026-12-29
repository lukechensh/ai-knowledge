---
title: 代表人物
desc: 不写履历，只看他们提出了什么方法、为什么可能有效，以及怎么检验。
layout: fields
updated: 2026-12-29
---
<h2 id="matt-pocock" data-status="未验证">Matt Pocock：先追问，再动手</h2>

开源了 [mattpocock/skills](https://github.com/mattpocock/skills)，一组小而可组合的 Agent 技能。

**主张**：最常见的失败是 Agent 没理解你要什么。开工前应先让它追问你。

**原理**：他的 `grilling` 技能把计划看成一棵决策树，每轮只问前提已经确定的问题，并附上推荐答案。能查到的事实由 Agent 自己去查，只有决定才交给人。这样能在写代码之前，把没说出口的假设问出来。

**证据**：仓库 README 给出的是个人经验和软件工程经典观点，没有看到对照数据。

**最小实验（待运行）**：准备一份故意漏掉几项关键决定的需求，答案预先锁定。一组直接做，一组先问一轮，比较最终符合了几项。

<h2 id="lauren-tan" data-status="未验证">Lauren Tan（poteto）：先有信任，再谈并行</h2>

曾在 React 团队开发 React Compiler，2026 年 11 月演讲时任职于 SpaceXSI；[pstack](https://github.com/cursor/plugins/tree/main/pstack) 的作者。

**主张**：产量来自信任，不是来自多开几个 Agent。信任是指没人盯着时，交回来的东西仍然合格。

**原理**：发现 Agent 犯错时，把纠正放到尽可能强的一层。越靠前，越不依赖 Agent 或人记得去看某条规则。

| 层级 | 做法 | 局限 |
|---|---|---|
| 1 | 改代码结构，让错误写不出来 | 需要改造代码，她认为最值得投入 |
| 2 | 静态检查、编译器和 CI | 只能拦住可以写成规则的问题 |
| 3 | 规则文件和技能 | Agent 可能没读到 |
| 4 | 风格指南和人工审查 | 跟不上大量改动 |
| 5 | 验证技能，实际运行并留下证据 | 能证明功能正确，不能证明性能或代码质量 |

**证据**：原始材料是 [2026-09-21 的 X 帖](https://x.com/poteto/status/2102050467505430555) 和帖内 38 分钟演讲：帖文标题称上月合入 2500 个 PR，[演讲解读](https://redreamality.com/blog/lauren-tan-poteto-trust-before-parallel/)称她在视频里说约 2000 个。她在 [2026-11-11 AI Engineer CODE 演讲](https://ai.engineer/code/2026/talks/lauren-tan)（[编辑文字稿](https://ai.engineer/talks/O_zcc6Xl12g-all-code-is-slop-except-mine)）又说个人上月约 3000 个、团队约 11000 个、revert 约 0.5%。这些数字都是本人或团队自述，没有对照，也没有独立数据。分层表来自 9 月演讲的五级顺序；11 月演讲改用四层表述（代码本身 → 静态检查 → 验证 → 规则文档）。她的公开材料按时间列在[资料时间线](people/lauren-tan.html)。

**最小实验**：我们测了两轮，初稿都没有违规，没能比较出差别。做法、结果和可复制的提示词见[写规则，还是写检查](guides/rules-to-checks.html)。
