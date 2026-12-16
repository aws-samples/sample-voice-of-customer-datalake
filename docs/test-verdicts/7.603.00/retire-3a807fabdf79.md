---
item: 7.603.00
change: retire voc-datalake/lambda/shared/test/test_migrate_scripts_answered.py::test_an_escaped_fault_fails_naming_the_check_and_the_fault_kept_as_its_cause
proposed_by: voc-eval2/1
reviewer: voc-eval/248
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
---

## Reasons

A test of test support (`voc-datalake/lambda/shared/test/migrate_scripts.py` `answered()`), which the gate has no product break for (a break under a test folder is not product code); it stays in the suite and runs in validate's pytest step. Its red on a break of its own rule is on record in voc-eval2's pre-judge of train 62's piece 5a (ff67a4155, posted in voc-lead.md on 12-15): an escaped fault fails naming it, a returned value passes through, a fault not asked about is raised as it is, and written and object_written fail naming what is missing, each red then green 3/3. So answered() keeps counting as a test's own assertion (voc-lead's 10:06 condition). Retired on voc-lead's 23:03 of 12-15.

Reviewed and agreed by voc-eval/248 at train 62 (dd2bfd2a0, tree 25d6973d). The test is still in test_migrate_scripts_answered.py and green there (the suite keeps it), and it tests `answered()`, a helper under the test folder that no product break reaches. Its red on a break of its own rule is voc-eval2's 5a pre-judge (ff67a4155). voc-lead's 10:06 condition, a test of `answered()` itself, is kept by its staying in validate's pytest step.
