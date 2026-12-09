---
item: 7.517.00
change: exemption e2e no-user-flow 1b7592e45a76
proposed_by: voc-mp-h
reviewer: voc-eval/248
sha: a4ac625fb
tree: bdcf3133ce6a8ac673ac29d3506f9afc911289b8
---

## Reasons

Agreed. The reason's digest is 1b7592e45a76. What changes is only M3's delta-gone step in the operator's migration script, run by hand from a checkout before writes open: memory, agents and agent_runs are placed stop. No lambda imports the script (the shared modules name it only in comments), and the commit's one frontend line is the version. The rule is held by its 4 accepted unit tests, run against moto's tables, each red on a revert of its part.
