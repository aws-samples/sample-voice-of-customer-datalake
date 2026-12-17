---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_no_plugins_recorded_refuses_before_any_lock_and_runs_nothing
digest: 480ecc6d1e79656fe80854ff259d06aa129d3e07e86c5312c3e55a01912675e7
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: 46489e50f
tree: 2f0adac58e26357d6b5ea53988a193ba3ce8f14c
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
@@ -1412,7 +1412,7 @@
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
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py F          [100%]
voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py:102: in test_no_plugins_recorded_refuses_before_any_lock_and_runs_nothing
E   AssertionError: assert ('ready', None, None) == ('refused', '...X2Y4A5B6C7D8')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_no_plugins_recorded_refuses_before_any_lock_and_runs_nothing
========================= 1 failed, 1 warning in 0.46s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py .          [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py .          [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py .          [100%]
========================= 1 passed, 1 warning in 0.43s =========================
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
- **Judged again** by voc-eval2/1 on tree a3204a8a at f2bcc5d58 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's 7.610.00 carry (at 46489e50f, tree 2f0adac5): 7.610.00 edited this test's file or a module it reads, which moved its digest, and rewrote the line the earlier Break was on. So the Break above is the earlier verdict's rule written again on today's line, the same product rule broken the same way; the Red and Green are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
