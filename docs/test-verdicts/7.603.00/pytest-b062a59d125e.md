---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_read_after_the_undo_not_ready_writes_nothing_back_and_keeps_the_mark[refused]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_read_after_the_undo_not_ready_writes_nothing_back_and_keeps_the_mark[refused]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A refused read after the undo is treated as ready, so the rollback writes back and unmarks instead of stopping rollback_reread_refused. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_rollback.py b/voc-datalake/scripts/workspaces/migrate_rollback.py
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -350,7 +350,7 @@
     if not cutover.wait_frozen(store, holder, timeout + 2 * cutover.CACHE_SECONDS):
         return {'status': m1.REFUSED, 'reason': LOCK_LOST}
     again = steps.reread(held, holder, default)
-    if again.get('status') != m1.READY:
+    if again.get('status') == m1.ERROR: # voc-eval2 break
         errored = again.get('status') == m1.ERROR
         why = again.get('reason') or again.get('error_code')
         told = {name: value for name, value in again.items()
```

## Red

```
_ test_a_read_after_the_undo_not_ready_writes_nothing_back_and_keeps_the_mark[refused] _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py:439: in test_a_read_after_the_undo_not_ready_writes_nothing_back_and_keeps_the_mark
    assert (report.get('status'), report.get('reason')) == (status, reason), report
E   AssertionError: {'status': 'ready', 'step': 'rollback', 'applied': True, 'checked_at': '2026-12-07T20:00:00+00:00', ...}
E   assert ('ready', None) == ('refused', '...read_refused')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_read_after_the_undo_not_ready_writes_nothing_back_and_keeps_the_mark[refused]
============================== 1 failed in 1.81s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_read_after_the_undo_not_ready_writes_nothing_back_and_keeps_the_mark[refused]
============================== 1 passed in 1.80s ===============================
```

```
============================== 1 passed in 1.83s ===============================
```

```
============================== 1 passed in 1.78s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a refused read after the undo is treated as ready, so the rollback writes back and unmarks instead of stopping rollback_reread_refused.).
- **real_path**: it drives the product's own code (migrate_rollback.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (report.get('status'), report.get('reason')) == (status, reason), report
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).
