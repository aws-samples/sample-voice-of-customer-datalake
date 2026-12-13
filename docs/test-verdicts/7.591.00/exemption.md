---
item: 7.591.00
change: exemption e2e live-only 56a40acaa322
proposed_by: voc-lead
reviewer: voc-eval2/1
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
---

## Reasons

Agreed. The reason's digest is 56a40acaa322. 7.591.00 (part A's follow-up: the engineering bucket's erasure) adds two rules to the retention worker's walk: a
reached engineering run held back by a live child it restarted, and a restart that lands during the walk. Both exist
only in voc-retention's worker with -c engineeringAgents=true over live engineering runs, which no dev mock or fixture
runs, so the worker's paths are live-only, checked in M3's rehearsal on a staged stack. The reason is now narrowed to
those paths, as my 22:42 asked: the erasure panel's held count and its follow-up are reachable on the dev mock (as
7.582.00's count is, in erasure-board-ballots.spec.ts), and the reason names that mock step as owed after train 58, not
covered by this exemption. Below the browser, the walk's two rules are pinned over the real code on moto
(test_engineering_objects_erasure.py) and the panel's held state by erasureEngineeringRuns.test.tsx, each accepted at
this train, red at its own assertion on a break of its rule.

Judged on voc-lead's train 58 at ad1817090 with the landing fix staged (tree 87e705c5), in a scratch tree made equal to
it.
