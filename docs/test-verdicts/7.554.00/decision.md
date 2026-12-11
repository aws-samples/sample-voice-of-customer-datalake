---
item: 7.554.00
change: kind feature -> no-behaviour
proposed_by: voc-lead-3h/author
reviewer: 
sha: 
tree: 
---

## Reasons

A change to the feature gate's own program (scripts/feature_gate/support_change.py, carry.py and cli.py: the support-change record, the owner's (B) of 2026-12-10), outside the pytest rootdir (voc-datalake/), so its tests cannot be registered as product tests; no product behaviour changes. Its tests, scripts/feature_gate/test/test_support_change.py (28 cases: the block taken out, the machine check against each second change, substitute, and on a planted repository the carry, check, the review and the revert), run in the features step of every validate.
