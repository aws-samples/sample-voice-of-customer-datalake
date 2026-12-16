---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_a_freeze_kept_under_a_mark_keeps_its_check_and_a_check_left_at_a_lift_is_said
digest: 2e20dc1a65d27d7261a878b4a667c18859b42eef97e38503fcffe9c24867bfe7
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: a6d0f373d
tree: a760b4aa18a9285824a69b6e20a335b9908f3938
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_a_freeze_kept_under_a_mark_keeps_its_check_and_a_check_left_at_a_lift_is_said
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A freeze kept under a mark also has its freeze check deleted, so the case the check exists for (a freeze kept with no hold) loses its alarm. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -375,1 +375,1 @@
-    if lifted_now and not store.delete_freeze_check(str(result.get('freeze_holder') or holder)):
+    if (lifted_now or kept == KEPT_MARKED) and not store.delete_freeze_check(str(result.get('freeze_holder') or holder)):  # voc-eval2 break
```

## Red

```
_ test_a_freeze_kept_under_a_mark_keeps_its_check_and_a_check_left_at_a_lift_is_said _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py:92: in test_a_freeze_kept_under_a_mark_keeps_its_check_and_a_check_left_at_a_lift_is_said
    assert kept.calls == []   # the case the check is for
    ^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert [('delete', '...-m3-earlier')] == []
E     
E     Left contains one more item: ('delete', 'migration-m3-earlier')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_a_freeze_kept_under_a_mark_keeps_its_check_and_a_check_left_at_a_lift_is_said
============================== 1 failed in 0.57s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_freeze_check_script.py::test_a_freeze_kept_under_a_mark_keeps_its_check_and_a_check_left_at_a_lift_is_said
============================== 1 passed in 0.41s ===============================
```

```
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.40s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a freeze kept under a mark also has its freeze check deleted, so the case the check exists for (a freeze kept with no hold) loses its alarm.).
- **real_path**: it drives the product's own code (migrate_cutover.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert kept.calls == [] fails with [('delete', 'migration-m3-earlier')]
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
