---
title: People
desc: No biographies. Only the method each person proposes, why it might work, and how to test it.
layout: fields
updated: 2026-12-29
---
<h2 id="matt-pocock" data-status="Not tested">Matt Pocock: Ask first, then build</h2>

Published [mattpocock/skills](https://github.com/mattpocock/skills), a set of small agent skills that can be combined.

**Claim**: The most common failure is an agent that misunderstood what you want. Have it question you before it starts.

**How it works**: His `grilling` skill treats a plan as a decision tree. Each round asks only questions whose prerequisites are settled, and suggests an answer to each. The agent looks up facts by itself and leaves only decisions to you. Unspoken assumptions come out before any code is written.

**Evidence**: The repository README offers personal experience and well-known software engineering ideas. We found no controlled data.

**Smallest test (not run yet)**: Write a request that leaves out several key decisions on purpose, and lock the answers in advance. One group builds right away, the other asks one round of questions first. Compare how many decisions the results match.

<h2 id="lauren-tan" data-status="Not tested">Lauren Tan (poteto): Trust first, then parallel</h2>

Worked on React Compiler in the React team, and was at SpaceXSI when she gave her November 2026 talk. Author of [pstack](https://github.com/cursor/plugins/tree/main/pstack).

**Claim**: Output comes from trust, not from running more agents. Trust means the work is still acceptable when nobody was watching.

**How it works**: When an agent makes a mistake, put the correction in the strongest layer you can. The higher the layer, the less it depends on an agent or a person remembering to read a rule.

| Layer | What to do | Limit |
|---|---|---|
| 1 | Change the code structure so the mistake cannot be written | Needs refactoring; she considers it the best investment |
| 2 | Static checks, compilers and CI | Only stop problems that can be written as rules |
| 3 | Rule files and skills | The agent may not have read them |
| 4 | Style guides and human review | Cannot keep up with a large volume of changes |
| 5 | Verification skills that run the product and keep evidence | Show that a feature works, not that it is fast or well written |

**Evidence**: The primary source is her [X post of 2026-09-21](https://x.com/poteto/status/2102050467505430555) and the 38-minute talk in it. The post title says 2500 PRs merged last month, while a [write-up of the talk](https://redreamality.com/blog/lauren-tan-poteto-trust-before-parallel/) says she mentions about 2000 in the video. In her [2026-11-11 AI Engineer CODE talk](https://ai.engineer/code/2026/talks/lauren-tan) ([edited transcript](https://ai.engineer/talks/O_zcc6Xl12g-all-code-is-slop-except-mine)) she gives about 3000 for herself last month, about 11000 for the team, and a revert rate of about 0.5%. All of these are self-reported by her or her team, with no control and no independent data. The table follows the five levels in her September talk; the November talk uses four (the code itself → static checks → verification → rule documents). Her public material is listed by date in the [timeline](people/lauren-tan.html).

**Smallest test**: We ran two rounds. Neither first draft broke a rule, so there was nothing to compare. The method, results and prompts to copy are in [Write a rule, or write a check](guides/rules-to-checks.html).
