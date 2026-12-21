---
item: 7.618.00
change: retire voc-datalake/lambda/api/test/test_settings_model_check.py::test_an_audit_that_fails_starts_no_check
proposed_by: voc-lead
reviewer: voc-eval/248
sha: b737a8ada
tree: 04e5d21acba93301d410fff42a03ece88f6aaa8d
---

## Reasons

7.623.00 parametrises it over the audit row's failure ([client-error], [botocore-error]) and changes its rule: a failed audit is a 503 'could not be started', not an escaped error. Its cases are registered under 7.623.00. voc-eval2, who recorded it, rejected it.
