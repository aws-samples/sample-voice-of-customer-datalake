---
item: 7.421.01
change: exemption all no-behaviour eea95ec412c6
proposed_by: voc-lead/t20
reviewer: voc-eval/248
sha: 6fb5eda3a
tree: da7bc0b4600d7389e61510725804aa237b7de7b6
---

## Reasons

Agreed. The reason's digest is eea95ec412c6. No person or deployment sees a change (a test file of the repo's own validate only), so no unit, e2e or regression test of the product could observe it. Read against its commit: scripts/validate.test.mjs alone changes (its CPU count read when each assertion uses it, `cpusNow()`, instead of once at load), with the version records and the CHANGELOG. No product file and no line of validate.sh changes, so nothing a deployment or a person sees can. The tests' expectations are the same formulas over the count; only when the count is read moves, so an affinity re-pinned under the test run (a supervisor's `taskset`) is the one the dry run's child also sees. A re-pin between that read and the child's spawn can still differ, a window of one spawn, not of the whole file.
