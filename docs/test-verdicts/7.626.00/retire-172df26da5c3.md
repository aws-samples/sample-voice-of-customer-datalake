---
item: 7.626.00
change: retire voc-datalake/lambda/shared/test/test_network_guard.py::test_a_test_that_fails_of_its_own_keeps_its_error_with_the_guards_words
proposed_by: voc-lead
reviewer: voc-eval/248
sha: 70aceb5cd
tree: f1d0083ff4e6a72d0bcff0e0e6fd8300da97e93a
---

## Reasons

a test of the test support: its break is in lambda/shared/test/network_guard.py (or validate.sh's pytest step), which the gate holds outside product code, so no product line decides it; it stays in its file and runs in every validate's pytest step; voc-eval2, who recorded it, rejected it
