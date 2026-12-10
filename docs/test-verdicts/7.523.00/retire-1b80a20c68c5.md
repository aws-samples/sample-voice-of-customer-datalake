---
item: 7.523.00
change: retire voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_nothing_expires_while_any_gone_source_stops_m3[voc-projects-key0-delta_not_built]
proposed_by: voc-mp-h
reviewer: voc-eval/248
sha: e95dcaafd
tree: 4034907de5b3e6d5f5af6726b802980e64e93a5b
---

## Reasons

7.541.00 places the review links (docshares) in M3's delta, so a gone review link with no deleted project is now refused delta_source_gone (counted docshares#not_a_route), no longer delta_not_built. The case's expected reason is its third value, so pytest names it anew and the old id runs nothing. The same case with its new reason, test_nothing_expires_while_any_gone_source_stops_m3[voc-projects-key0-delta_source_gone], is registered under 7.541.00, and is to be registered under 7.523.00 in its place once this retirement is agreed (one entry per test function in an item); the test still pins what it did: one gone source the apply cannot carry stops the walk before any expiry.

Agreed. 7.541.00 (e95dcaafd) places the review links in M3's delta, so the case's expected reason, its third value, is now delta_source_gone and pytest names the case anew; the old id runs nothing. The rule is pinned by test_nothing_expires_while_any_gone_source_stops_m3[voc-projects-key0-delta_source_gone], accepted under 7.541.00 (voc-eval/248), red at its own assertion on a break of that rule (no project state judged a delete under way).
