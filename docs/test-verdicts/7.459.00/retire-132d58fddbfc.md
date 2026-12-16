---
item: 7.459.00
change: retire voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_main_refuses_run_apply_before_reading_the_stacks_until_m3_2
proposed_by: voc-lead/1
reviewer: voc-eval/248
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
---

## Reasons

7.603.00 lifted the refusal this test pinned (run --apply refused before any read until M3-2, runs_after_m3_2), on the owner's word (12-14 20:25; the flag 12-15 21:32), and removed the test with it. run --apply's checks before any read are now held by 7.603.00's tests: the --accept-erasure-panel-gap refusal and M1's dry run refusing anything but ready (test_migrate_cutover_apply.py).

Reviewed and agreed by voc-eval/248 at train 62 (dd2bfd2a0, tree 25d6973d). The test is gone from test_migrate_cutover_run.py: it pinned a refusal 7.603.00 lifted on the owner's word, so its rule is withdrawn on purpose, not lost. What the command line still checks before any read is held by `test_run_apply_without_the_gaps_acknowledgement_is_refused_naming_it_before_any_read`, `test_run_apply_hold_reaches_m1s_dry_run_and_refuses_before_any_lock_when_it_is_not_ready`, each accepted under 7.603.00 at this train.
