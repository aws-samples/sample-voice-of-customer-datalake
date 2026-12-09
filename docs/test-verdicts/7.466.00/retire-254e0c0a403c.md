---
item: 7.466.00
change: retire voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_nothing_expires_while_any_gone_source_stops_m3[voc-aggregates-key0-delta_not_built]
proposed_by: voc-mp-h/author
reviewer: 
sha: 
tree: 
---

## Reasons

7.523.00 builds feedback_forms' apply, so this case of the test (a gone form refused delta_not_built, nothing expiring) no longer holds: the form is deleted now. The case is replaced on purpose by a company persona's (still a delete family with no apply), test_nothing_expires_while_any_gone_source_stops_m3[voc-projects-key0-delta_not_built], registered under 7.523.00. The test's rule (one gone source the apply cannot carry stops it before any delete) is unchanged.
