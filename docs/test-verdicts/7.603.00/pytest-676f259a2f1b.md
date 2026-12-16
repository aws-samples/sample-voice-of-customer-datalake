---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_no_plugins_recorded_refuses_before_any_lock_and_runs_nothing
digest: a5778a70847cc4141912e0a41eab48418b3f79a437034572905b6563bcaec637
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_no_plugins_recorded_refuses_before_any_lock_and_runs_nothing
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

No recorded plugins (None) no longer refuses, so the run goes on to size, build the steps and run. (Refitted on the carried tree: The isinstance(default, str) guard became its own early return before the plugins check; the pre-judge broke the same rule before the line moved.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1358,1 +1358,1 @@
-    if wiring.enabled_plugins(aggregates, default) is None:
+    if wiring.enabled_plugins(aggregates, default) is False:  # voc-eval2 break
```

## Red

```
______ test_no_plugins_recorded_refuses_before_any_lock_and_runs_nothing _______
<scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py:102: in test_no_plugins_recorded_refuses_before_any_lock_and_runs_nothing
    assert (answer.get('status'), answer.get('reason'), answer.get('workspace_id')) == (
E   AssertionError: assert ('ready', None, None) == ('refused', '...X2Y4A5B6C7D8')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_no_plugins_recorded_refuses_before_any_lock_and_runs_nothing
============================== 1 failed in 0.42s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_no_plugins_recorded_refuses_before_any_lock_and_runs_nothing
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.39s ===============================
```

```
============================== 1 passed in 0.39s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (no recorded plugins (None) no longer refuses, so the run goes on to size, build the steps and run. (Refitted on the carried tree: The isinstance(default, str) guard became its own early return before the plugins check; the pre-judge broke the same rule before the line moved.)).
- **real_path**: it drives the product's own code (migrate_cutover.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (answer.get('status'), answer.get('reason'), answer.get('workspace_id')) == ('refused', 'plugins_not_recorded', DEFAULT) fails: status 'ready'
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
