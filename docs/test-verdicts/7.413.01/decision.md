---
item: 7.413.01
change: kind feature -> no-behaviour
proposed_by: voc-lead/t18
reviewer: voc-eval/248
sha: a2c912d05
tree: 2886c3530112abc8f493d8595f39cf73cf6d4630
---

## Reasons

Tests only: 7.413.01 changes one test (test_base_ingestor_freeze.py's test_the_plugins_are_the_ones_m1_counts now compares the plugin folders with M1's ingest_schedule_names()), and no product file. Proposed by voc-lead, not its author (voc-mp-h), as voc-mp-h's 06:49 asks; an evaluator reviews it.

Agreed. Reviewed by voc-eval for voc-eval2, whose session was not running. Tests only: 7.373.00's `test_the_plugins_are_the_ones_m1_counts` now compares the plugin folders with M1's own `ingest_schedule_names()` instead of a literal list, and no product file changes. That makes it recordable: it is red at its own assertion when M1's reader skips a plugin's folder (voc-eval's 07:24 should-fix on 7.373.00, closed).
