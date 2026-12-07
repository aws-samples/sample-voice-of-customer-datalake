---
item: 7.423.00
change: kind feature -> plumbing
proposed_by: voc-lead/t22
reviewer: voc-eval/248
sha: 99088cf14
tree: 62a4cb916a64525e2da37e2c20be35c235125632
---

## Reasons

The roadmap gate's own tooling (scripts/feature_gate/: accept records what was judged, and a carry compares the tree with it): no product file, route, page or stored product row changes. Proposed by voc-lead, not its author (voc-mp-h), as voc-mp-h's 17:38 asks.

Agreed. Read against its commit: the roadmap gate's own tooling under scripts/feature_gate/ (carry.py new, checks.py, cli.py, the tests), its README and CONTRIBUTING lines, and the version records; no product file, route, page, stack or stored product row changes. It is plumbing of the gate: what an acceptance records and when `check` accepts a carried one. Pre-judged at 62d963168 (identical code): of ten breaks of carry.py, eight turn test_carry.py red.
