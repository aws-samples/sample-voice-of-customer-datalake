---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_no_plugins_recorded_refuses_before_any_lock_and_runs_nothing
digest: d0670790e5565bba8ff9d887997a77730a0499aa574b31cf6adc6e20c97f8111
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_no_plugins_recorded_refuses_before_any_lock_and_runs_nothing
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

No plugins recorded is no longer refused before any lock.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1435,7 +1435,7 @@
         plugins = wiring.enabled_plugins(aggregates, default)
     except wiring.routes.RouteStopped as stopped:   # (7.610.00: the run records' page cap, by its own name)
         return m2.Reporter(step, True, now)(m1.REFUSED, reason=stopped.reason, workspace_id=default)
-    if plugins is None:
+    if plugins is False:  # voc-eval break
         return m2.Reporter(step, True, now)(m1.REFUSED, reason=opening.PLUGINS_NOT_RECORDED, workspace_id=default)
     floor = max_pages or wiring.routes.MAX_PAGES
     scan = wiring.scan_pages(*wiring.participants_size(aws, deployment.family_tables['voc-participants']), floor=floor)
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
============================== 1 failed in 1.75s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_no_plugins_recorded_refuses_before_any_lock_and_runs_nothing
============================== 1 passed in 1.72s ===============================
```

```
============================== 1 passed in 1.73s ===============================
```

```
============================== 1 passed in 1.70s ===============================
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
- **Judged again** by voc-eval2/1 on tree ce091766 at d07d4817f885818a811b738ce093d46a3d95b4aa (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 00:56 split of d07d4817f's moves.
