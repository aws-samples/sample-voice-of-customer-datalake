---
item: 7.618.00
change: retire voc-datalake/lambda/shared/test/test_model_check.py::test_the_reads_are_fresh_only_when_the_quota_re_read_says_so[True]
proposed_by: voc-lead
reviewer: voc-eval/248
sha: b737a8ada
tree: 04e5d21acba93301d410fff42a03ece88f6aaa8d
---

## Reasons

7.623.00 reads the quotas fresh on every check (test_model_capacity_fresh_quotas.py), so the re-read flag this case held is gone; voc-eval2, who recorded it, rejected it
