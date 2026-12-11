---
item: 7.555.00
change: kind feature -> no-behaviour
proposed_by: voc-lead-3h/author
reviewer: 
sha: 
tree: 
---

## Reasons

A fix of the feature gate's own program (scripts/feature_gate/carry.py: the support-change record's digest route), outside the pytest rootdir (voc-datalake/), so its tests cannot be registered as product tests; no product behaviour changes. Its test, scripts/feature_gate/test/test_support_change.py::test_product_code_changed_beside_the_recorded_conftest_still_carries_on_the_digest (red before the fix), and the file's 31 other cases run in the features step of every validate.
