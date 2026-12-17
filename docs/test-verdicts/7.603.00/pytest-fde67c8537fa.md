---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_opt_outs_the_read_after_the_undo_names_are_written_back_before_the_unmark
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_opt_outs_the_read_after_the_undo_names_are_written_back_before_the_unmark
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The rollback hands the write-back every opt-out the read after the undo named except the first, so one person is never written back. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_rollback.py b/voc-datalake/scripts/workspaces/migrate_rollback.py
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -357,7 +357,7 @@
                 if name not in ('status', 'reason', 'error_code', comparing.UNSUBSCRIBED_BACK, *REPORT_KEYS)}
         return {'status': m1.ERROR if errored else m1.REFUSED, 'reason': REREAD_ERROR if errored else REREAD_REFUSED,
                 **({'compare_reason': str(why)} if why is not None else {}), **told}
-    counts = dict(steps.write_back(list(again.get(comparing.UNSUBSCRIBED_BACK) or []), default, holder,
+    counts = dict(steps.write_back(list(again.get(comparing.UNSUBSCRIBED_BACK) or [])[1:], default, holder, # voc-eval2 break
                                    lambda: store.renew_lock(holder)))
     if counts.pop('lock_lost', False):
         return {'status': m1.REFUSED, 'reason': LOCK_LOST, **counts}
```

## Red

```
_ test_the_opt_outs_the_read_after_the_undo_names_are_written_back_before_the_unmark _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py:413: in test_the_opt_outs_the_read_after_the_undo_names_are_written_back_before_the_unmark
    assert world.log[:5] == [f'compare:{HOLDER}:{OURS}', 'unroute:apply', f'reread:{HOLDER}:{OURS}', 'write-back:2',
E   AssertionError: assert ['compare:mig...:1', 'unmark'] == ['compare:mig...:2', 'unmark']
E     
E     At index 3 diff: 'write-back:1' != 'write-back:2'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_opt_outs_the_read_after_the_undo_names_are_written_back_before_the_unmark
============================== 1 failed in 1.94s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_opt_outs_the_read_after_the_undo_names_are_written_back_before_the_unmark
============================== 1 passed in 1.89s ===============================
```

```
============================== 1 passed in 1.82s ===============================
```

```
============================== 1 passed in 1.82s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the rollback hands the write-back every opt-out the read after the undo named except the first, so one person is never written back.).
- **real_path**: it drives the product's own code (migrate_rollback.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert world.log[:5] == [f'compare:{HOLDER}:{OURS}', 'unroute:apply', f'reread:{HOLDER}:{OURS}', 'write-back:2',
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).
