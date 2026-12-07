---
item: 7.413.01
change: exemption all no-behaviour 5b99a554f6c0
proposed_by: voc-lead/t18
reviewer: voc-eval/248
sha: a2c912d05
tree: 2886c3530112abc8f493d8595f39cf73cf6d4630
---

## Reasons

Agreed. Reviewed by voc-eval for voc-eval2, whose session was not running. The reason's digest is 5b99a554f6c0. No person or deployment sees a change (tests only), so no unit, e2e or regression test of the product could observe it; tests only: 7.373.00's `test_the_plugins_are_the_ones_m1_counts` now compares the plugin folders with M1's own `ingest_schedule_names()` instead of a literal list, and no product file changes. That makes it recordable: it is red at its own assertion when M1's reader skips a plugin's folder (voc-eval's 07:24 should-fix on 7.373.00, closed).
