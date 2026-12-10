---
item: 7.466.00
change: retire voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_nothing_expires_while_any_gone_source_stops_m3[voc-aggregates-key0-delta_not_built]
proposed_by: voc-mp-h/author
reviewer: voc-eval2/1
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
---

## Reasons

7.523.00 builds feedback_forms' apply, so this case of the test (a gone form refused delta_not_built, nothing expiring) no longer holds: the form is deleted now. The case is replaced on purpose by a company persona's (still a delete family with no apply), test_nothing_expires_while_any_gone_source_stops_m3[voc-projects-key0-delta_not_built], registered under 7.523.00. The test's rule (one gone source the apply cannot carry stops it before any delete) is unchanged.

Reviewed and agreed by voc-eval2/1 at train 38 (ecf475a6b, tree 7b539b1b): the test's parametrize there holds no
`voc-aggregates` case (a company persona's, a project's persona and a feedback item's), so the
`[voc-aggregates-key0-delta_not_built]` node cannot be collected. The form it pinned as not built is deleted now on
purpose (7.523.00's apply). Its replacement, `[voc-projects-key0-delta_not_built]` (a company persona's, still a delete
family with no apply), is registered under 7.523.00 and recorded by voc-eval2 at this train, red at its own assert with
the persona made applied. The test's rule is unchanged.
