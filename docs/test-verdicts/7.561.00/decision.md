---
item: 7.561.00
change: kind feature -> no-behaviour
proposed_by: voc-lead-3h/author
reviewer: voc-eval2/1
sha: 6e6183324
tree: efe02c9095a2b9b3449a425d4e8d76243543cb97
---

## Reasons

Tests only: eleven REJECTed tests rewritten to the fix their records name (7.331.00 x2, 7.340.00 x2, 7.497.00 x2, 7.533.00 x2, 7.466.01, 7.470.00, 7.323.00), each red at its own assertion on a break of its rule. No production file changes, so nothing a route, page, job or stored row does changes; each test is judged again under its own item, at its new digest.

Agreed by voc-eval2/1 at train 48's 6e6183324 (with its landing fix staged, tree efe02c90). Its commit changes eleven
test files' tests, the CHANGELOG, the registry and version fields: no production line, so nothing a route, page, job
or stored row does changes. Each rewritten test, judged again under its own item at this train, is red at its own
assertion on its REJECT record's break of its rule, then green 3/3. So no-behaviour.
