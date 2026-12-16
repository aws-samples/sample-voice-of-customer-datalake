---
item: 7.537.00
change: retire voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_command_line_refuses_the_apply_before_any_read
proposed_by: voc-lead/1
reviewer: voc-eval/248
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
---

## Reasons

7.603.00 lifted the refusal this test pinned (rollback --apply refused before any read, compare_not_built), on the owner's word (12-14 20:25), and removed the test with it. rollback --apply's checks before any read are now held by 7.603.00's test_rollback_apply_with_no_region_is_refused_before_any_read and its compare's tests.

Reviewed and agreed by voc-eval/248 at train 62 (dd2bfd2a0, tree 25d6973d). The test is gone from test_migrate_rollback.py: it pinned a refusal 7.603.00 lifted on the owner's word, so its rule is withdrawn on purpose, not lost. What the command line still checks before any read is held by `test_rollback_apply_with_no_region_is_refused_before_any_read`, each accepted under 7.603.00 at this train.
