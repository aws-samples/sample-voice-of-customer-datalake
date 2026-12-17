---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_read_after_the_undo_waits_out_an_opt_out_still_in_flight
digest: 563faa10aace1ea2f83370a859b477a51fe30425a9526fa010a98affd407c148
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: 0d356a131
tree: cef37354e41af05cd238c97505969e12e18e2d15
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
@@ -345,7 +345,7 @@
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
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback.py F               [100%]
voc-datalake/lambda/shared/test/test_migrate_rollback.py:448: in test_the_read_after_the_undo_waits_out_an_opt_out_still_in_flight
E   AssertionError: assert 930 == (900 + (2 * 30))
E    +  where 930 = <shared.test.test_migrate_rollback.Rollback object at 0xf064847346e0>.slept_before_reread
E    +  and   30 = <module 'migrate_cutover' from 'voc-datalake/scripts/workspaces/migrate_cutover.py'>.CACHE_SECONDS
E    +    where <module 'migrate_cutover' from 'voc-datalake/scripts/workspaces/migrate_cutover.py'> = <module 'migrate_rollback' from 'voc-datalake/scripts/workspaces/migrate_rollback.py'>.cutover
FAILED voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_read_after_the_undo_waits_out_an_opt_out_still_in_flight
========================= 1 failed, 1 warning in 0.53s =========================
```

## Green

After `migrate_rollback.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback.py .               [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback.py .               [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback.py .               [100%]
========================= 1 passed, 1 warning in 0.44s =========================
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
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's carry (at 46489e50f, tree 2f0adac5), for its own evaluator, voc-eval2: train 7.610.00's carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's carry (at 0d356a131, tree cef37354): train 7.610.00's carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
