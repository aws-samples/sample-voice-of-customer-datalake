---
item: 7.423.00
change: exemption all no-behaviour b0cbd278cc94
proposed_by: voc-lead/t22
reviewer: voc-eval/248
sha: 99088cf14
tree: 62a4cb916a64525e2da37e2c20be35c235125632
---

## Reasons

Agreed. The reason's digest is b0cbd278cc94. No person or deployment sees a change, so no unit, e2e or regression test of the product could observe it. Read against its commit: the roadmap gate's own tooling under scripts/feature_gate/ (carry.py new, checks.py, cli.py, the tests), its README and CONTRIBUTING lines, and the version records; no product file, route, page, stack or stored product row changes. It is plumbing of the gate: what an acceptance records and when `check` accepts a carried one. Pre-judged at 62d963168 (identical code): of ten breaks of carry.py, eight turn test_carry.py red. The ninth is closed by the train's landing fix (staged tree daad1727): test_a_change_three_support_modules_away_refuses_the_carry, a chain test -> SUPPORT -> DEEP -> DEEPER with only DEEPER changed, is the one test of the file red at its own assertion with support_closure's `if _support(dep): queue.append(dep)` off, green 3/3 with it restored, and the file's 70 green. The tenth, the 'joined the evidence' branch, stays a nit (a changed importer shows the same change).
