---
title: 代表项目
desc: 能缩成小实验的代表项目和工具。这是首批名单，不是完整榜单。
layout: fields
updated: 2026-12-31
---
<h2 id="swe-agent" data-status="未验证">2024 · SWE-agent</h2>

**主张**：语言模型是一类新的软件用户，需要为它专门设计操作界面。

**原理**：普通命令行的输出可能过长，编辑出错时反馈也少。SWE-agent 为模型定制了查看、搜索和编辑代码的命令，让它每一步都得到简短、明确的反馈。模型没有变，变的是它能看到和能操作的东西。

**证据**：论文报告在 SWE-bench 上一次通过率 12.5%，在 HumanEvalFix 上 87.7%。

**最小实验（待运行）**：同一模型修同一批小缺陷，一组用普通命令行，一组用带行号和语法检查的编辑命令，比较成功数和调用次数。

**来源**：[论文](https://arxiv.org/abs/2405.15793) · [代码](https://github.com/SWE-agent/SWE-agent)

<h2 id="gepa" data-status="未验证">2025 · GEPA</h2>

**主张**：让模型读自己的执行过程，用文字总结失败原因再改提示词，可以超过强化学习。

**原理**：强化学习通常只得到一个分数，不知道错在哪里。文字反思保留了具体原因，所以每次尝试能提供更多信息。GEPA 还会保留多个各有所长的版本，再把经验合并。

**证据**：论文在 6 个任务上比 GRPO 平均高 6%，最多高 20%，采样次数最多少 35 倍。

**最小实验（待运行）**：同样的尝试次数，一组只看到得分，一组能看到失败过程，比较改出的提示词在新题上的得分。

**来源**：[论文](https://arxiv.org/abs/2507.19457) · [代码](https://github.com/gepa-ai/gepa)

<h2 id="skillsbench" data-status="未验证">2026 · SkillsBench</h2>

**主张**：技能有没有用，要在相同任务上做「有技能」和「无技能」的成对比较。

**原理**：技能把专家的操作步骤直接交给模型，减少它自己摸索。但内容太多会占用上下文，也会让重点变得不清楚，所以多不等于好。

**证据**：87 个任务、18 种模型与工具组合，平均通过率从 33.9% 升到 50.5%。最多三个模块的精简技能，优于更大或求全的技能包。

```bars
平均通过率（%）
有精选技能 | 50.5 | main
无技能 | 33.9
```

**最小实验（待运行）**：同一任务分三组：无技能、精简技能、冗长技能，比较通过率和 token 用量。

**来源**：[论文](https://arxiv.org/abs/2602.12670)

<h2 id="orca" data-status="未验证">2026 · Orca</h2>

**主张**：给每个编程 Agent 一份独立的代码目录，多个任务就能同时进行，不会互相改坏文件。

**原理**：Orca 是开源的 Agent 工作台，可以运行 Claude Code、Codex 等命令行 Agent。它用 Git 自带的 worktree 功能，为每个任务建立单独的目录和分支。大任务还可以交给一个 Agent 拆分，由它启动其他 Agent 并收回结果。

```steps
建目录 | 每个任务有自己的分支和文件
分别做 | 各个 Agent 只改自己的目录
看差异 | 逐个检查改动，再退回修改
合并 | 改到同一处时，仍要处理冲突
```

**证据**：官方文档说明了隔离方式。我们看过的项目说明和三篇文档里，没有并行后更快或质量更好的对照数据。

**最小实验**：我们用下面的 Git 命令检查了隔离的边界，没有测试 Orca 本身，也没有测试 Agent 的效率。结果是：三个目录里的文件互不影响；`.env` 这类被 Git 忽略的文件不会带过去；两边改同一行，合并时仍然冲突。

所以拆任务时，先确认各任务不改同一处代码。缺少的本地配置可以写进 Orca 的 `.worktreeinclude`，创建目录时会复制过去。在同一台电脑上运行时，端口和数据库也不会因为换了目录而分开，需要另外设置。

```prompt
检查独立目录隔离了什么 | 已在 macOS 测试，在终端运行，不调用模型
cd "$(mktemp -d)" && git init -q -b main app && cd app
git config user.name test && git config user.email test@example.com
echo ".env" > .gitignore; echo "KEY=demo" > .env; echo "red" > color.txt
git add . && git commit -qm init
git worktree add -q ../w1 -b w1 && git worktree add -q ../w2 -b w2
echo "blue" > ../w1/color.txt; echo "green" > ../w2/color.txt
echo "1. 三个目录的内容，应为 red blue green"; cat color.txt ../w1/color.txt ../w2/color.txt
echo "2. 查找 .env，应提示文件不存在"; ls ../w1/.env
git -C ../w1 commit -qam w1; git -C ../w2 commit -qam w2
echo "3. 合并两个分支，应出现 CONFLICT"; git merge -q w1; git merge w2
```

**来源**：[官网](https://orca.dev) · [代码](https://github.com/stablyai/orca) · [独立目录](https://orca.dev/docs/model/worktrees) · [多 Agent 协作](https://orca.dev/docs/cli/orchestration) · [运行方式](https://orca.dev/docs/ways-to-run)
