---
item: 7.523.00
change: retire voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_nothing_expires_while_any_gone_source_stops_m3[voc-projects-key0-delta_not_built]
proposed_by: voc-mp-h
reviewer: 
sha: 
tree: 
---

## Reasons

7.541.00 places the review links (docshares) in M3's delta, so a gone review link with no deleted project is now refused delta_source_gone (counted docshares#not_a_route), no longer delta_not_built. The case's expected reason is its third value, so pytest names it anew and the old id runs nothing. The same case with its new reason, test_nothing_expires_while_any_gone_source_stops_m3[voc-projects-key0-delta_source_gone], is registered under 7.541.00, and is to be registered under 7.523.00 in its place once this retirement is agreed (one entry per test function in an item); the test still pins what it did: one gone source the apply cannot carry stops the walk before any expiry.
