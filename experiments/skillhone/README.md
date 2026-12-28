# SkillHone 最小实验

结论与局限见[网站页面](https://lukechensh.github.io/ai-knowledge/papers/skillhone.html)。

- `PLAN.md`：预先登记，以及试跑后的变更
- `LOCK`：标准答案、脚本和登记文件的哈希。答案哈希从试跑前到结束没有变过；脚本哈希随登记的变更更新
- `run.py`：出题、评分和调用模型
- `trace.py`：逐轮列出每个字段的得分，不调用模型，例如 `python3 trace.py codex`
- `runs/`：每次调用的完整提示词、输出和用量

用量说明：`gemini-result.json` 里的 591848 没有算入 6 次命中缓存的输入，补上后约 82 万。其中最后一次的缓存量（37587）是实测值，其余 5 次按它估算。
