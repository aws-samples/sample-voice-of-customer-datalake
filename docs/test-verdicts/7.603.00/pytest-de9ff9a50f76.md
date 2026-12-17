---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_script.py::test_a_run_that_stops_before_its_mark_keeps_the_freeze_while_the_switch_is_on
digest: b692183cf9117de9226b6f204b4234f58aaff00350abf5c1bef1a9e7e933c53a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: d07d4817f885818a811b738ce093d46a3d95b4aa
tree: ce091766a6d89fbce1887c5d370395e3648e6927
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_script.py::test_a_run_that_stops_before_its_mark_keeps_the_freeze_while_the_switch_is_on
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

_lift no longer keeps the freeze when a function carries the switch at the run's end, so it deletes the row. (Refitted on the carried tree: Only the trailing comment's version tag changed (7.619.00 -> 7.603.00); the pre-judge broke the same rule before the line moved.) In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -408,7 +408,7 @@
             # no routes and default read-only (the GO agent's 00:4x)
             print('a mark exists: the freeze row stays, for the opening of writes or the rollback', file=sys.stderr)
             return False, KEPT_MARKED
-        if store.projects_switch_on():   # deployed during the run: lifted, nobody's keys would serve (7.603.00)
+        if store.projects_switch_on() is None:  # voc-eval2 break
             print("a function carries the projects' switch: the freeze row stays; redeploy without it, then unfreeze",
                   file=sys.stderr)
             return False, KEPT_SWITCH_ON
```

## Red

```
_ test_a_run_that_stops_before_its_mark_keeps_the_freeze_while_the_switch_is_on _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_script.py:361: in test_a_run_that_stops_before_its_mark_keeps_the_freeze_while_the_switch_is_on
    assert (lifted, why) == (False, 'kept_projects_switch_on')
E   AssertionError: assert (True, None) == (False, 'kept...ts_switch_on')
E     
E     At index 0 diff: True != False
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_script.py::test_a_run_that_stops_before_its_mark_keeps_the_freeze_while_the_switch_is_on
============================== 1 failed in 1.68s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_script.py::test_a_run_that_stops_before_its_mark_keeps_the_freeze_while_the_switch_is_on
============================== 1 passed in 1.73s ===============================
```

```
============================== 1 passed in 1.72s ===============================
```

```
============================== 1 passed in 1.71s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (_lift no longer keeps the freeze when a function carries the switch at the run's end, so it deletes the row. (Refitted on the carried tree: Only the trailing comment's version tag changed (7.619.00 -> 7.603.00); the pre-judge broke the same rule before the line moved.)).
- **real_path**: it drives the product's own code (migrate_cutover.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (lifted, why) == (False, 'kept_projects_switch_on') fails: (True, None)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree ce091766 at d07d4817f885818a811b738ce093d46a3d95b4aa (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 00:56 split of d07d4817f's moves.
