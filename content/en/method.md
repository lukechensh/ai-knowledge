---
title: How we test
desc: Use the fewest calls that show whether a claim points the right way, instead of rerunning the whole paper.
layout: article
updated: 2026-12-28
---
## Five steps for every claim

1. **Claim**: what it says, with the original numbers and their source.
2. **How it works**: why it should help, and which part it cannot do without.
3. **Smallest test**: pick one core claim and change only one condition.
4. **Verdict**: grade it with the table below and attach the raw output.
5. **Lesson**: when it applies, and when it does not.

## Verdicts

| Verdict | Condition |
|---|---|
| Reproduced | Two models, run independently, both point the same way as the claim |
| Partly reproduced | Only one model agrees, or it holds only for some of the tasks |
| Not reproduced | The test was valid but did not show the claimed difference |
| Not tested | No test has been run, or the test itself was invalid |

A small sample only shows direction. “Reproduced” does not mean the exact scores in the paper were confirmed.

## Who runs the tests

- Codex and Gemini each run the same test on their own and cannot see each other's results.
- Claude does not take part by default and needs separate approval.
- Reference answers are written before the run. A script does the scoring, so no model grades itself.

## Keeping usage low

- By default each model gets at most 20 calls or 300,000 tokens per test, whichever comes first. If a trial run shows that is not enough, we give the reason and get separate approval.
- Anything a script can compute does not go to a model, and several questions are merged into one call.
- We run once to measure real usage, then decide whether to continue.
