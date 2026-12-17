---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_read_after_the_undo_waits_out_an_opt_out_still_in_flight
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_read_after_the_undo_waits_out_an_opt_out_still_in_flight
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The wait before the read after the undo covers the longest timeout plus one reader's cache instead of two. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_rollback.py b/voc-datalake/scripts/workspaces/migrate_rollback.py
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -347,7 +347,7 @@
     timeout = store.longest_timeout()
     if timeout is None:
         return {'status': m1.REFUSED, 'reason': TIMEOUT_UNKNOWN}
-    if not cutover.wait_frozen(store, holder, timeout + 2 * cutover.CACHE_SECONDS):
+    if not cutover.wait_frozen(store, holder, timeout + cutover.CACHE_SECONDS): # voc-eval2 break
         return {'status': m1.REFUSED, 'reason': LOCK_LOST}
     again = steps.reread(held, holder, default)
     if again.get('status') != m1.READY:
```

## Red

```
______ test_the_read_after_the_undo_waits_out_an_opt_out_still_in_flight _______
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py:451: in test_the_read_after_the_undo_waits_out_an_opt_out_still_in_flight
    assert world.slept_before_reread == 900 + 2 * script.cutover.CACHE_SECONDS
E   AssertionError: assert 930 == (900 + (2 * 30))
E    +  where 930 = <shared.test.test_migrate_rollback.Rollback object at 0xfb7729acd940>.slept_before_reread
E    +  and   30 = <module 'migrate_cutover' from '<scratch>/voc-datalake/scripts/workspaces/migrate_cutover.py'>.CACHE_SECONDS
E    +    where <module 'migrate_cutover' from '<scratch>/voc-datalake/scripts/workspaces/migrate_cutover.py'> = <module 'migrate_rollback' from '<scratch>/voc-datalake/scripts/workspaces/migrate_rollback.py'>.cutover
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_read_after_the_undo_waits_out_an_opt_out_still_in_flight
============================== 1 failed in 1.91s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_read_after_the_undo_waits_out_an_opt_out_still_in_flight
============================== 1 passed in 1.88s ===============================
```

```
============================== 1 passed in 1.85s ===============================
```

```
============================== 1 passed in 1.80s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the wait before the read after the undo covers the longest timeout plus one reader's cache instead of two.).
- **real_path**: it drives the product's own code (migrate_rollback.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert world.slept_before_reread == 900 + 2 * script.cutover.CACHE_SECONDS
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).
