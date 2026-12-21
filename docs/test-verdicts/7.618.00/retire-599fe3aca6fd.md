---
item: 7.618.00
change: retire voc-datalake/lambda/shared/test/test_model_check.py::test_a_transient_read_with_no_verdict_before_it_fails_closed
proposed_by: voc-lead
reviewer: voc-eval/248
sha: b737a8ada
tree: 04e5d21acba93301d410fff42a03ece88f6aaa8d
---

## Reasons

7.623.00's F3 ruling: a transient read with no verdict before it is usable (no check yet), not closed; pinned in test_model_pick.py's shared cases and test_model_config_check.py's cold-container cases; voc-eval2, who recorded it, rejected it
