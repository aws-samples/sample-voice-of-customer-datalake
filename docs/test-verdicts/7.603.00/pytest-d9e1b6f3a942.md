---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_switch_deployed_during_the_rollback_keeps_the_freeze_before_its_lift
digest: 654a557176b489fa2059160032f498060310ad72bf56a1837198e7ee93c4075e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: ab314f6812627aaad5376a2c10408a43b9527db3
tree: 7f93c54a69506de54aa49d11650de9d2bd8c578e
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_switch_deployed_during_the_rollback_keeps_the_freeze_before_its_lift
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The deploy is no longer read again right before the freeze's lift.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_rollback.py b/voc-datalake/scripts/workspaces/migrate_rollback.py
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -379,7 +379,7 @@
     if not cutover.wait_frozen(store, holder, timeout + 2 * cutover.CACHE_SECONDS):
         return report(m1.REFUSED, reason=LOCK_LOST, **shown)
     # read again: the waits are long, and a deploy may have landed meanwhile
-    refused = deploy_refusal(store)
+    refused = None  # voc-eval break
     if refused is not None:
         return report(**refused, **shown)
     if not store.delete_freeze(cutover.HOLDER_PREFIX):
```

## Red

```
_ test_a_switch_deployed_during_the_rollback_keeps_the_freeze_before_its_lift __
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py:663: in test_a_switch_deployed_during_the_rollback_keeps_the_freeze_before_its_lift
    assert (report.get('status'), report.get('reason')) == ('refused', 'projects_switch_on'), report
E   AssertionError: {'status': 'ready', 'step': 'rollback', 'applied': True, 'checked_at': '2026-12-07T20:00:00+00:00', ...}
E   assert ('ready', None) == ('refused', '...ts_switch_on')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_switch_deployed_during_the_rollback_keeps_the_freeze_before_its_lift
============================== 1 failed in 1.83s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_switch_deployed_during_the_rollback_keeps_the_freeze_before_its_lift
============================== 1 passed in 1.83s ===============================
```

```
============================== 1 passed in 1.81s ===============================
```

```
============================== 1 passed in 1.82s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the deploy check is no longer read again right before the lift, so a switch deployed during the rollback's waits does not keep the freeze: it is lifted.).
- **real_path**: it drives the product's own code (migrate_rollback.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (report.get('status'), report.get('reason')) == ('refused', 'projects_switch_on'), report  (in the test function; the report is ready, rolled_back)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).
