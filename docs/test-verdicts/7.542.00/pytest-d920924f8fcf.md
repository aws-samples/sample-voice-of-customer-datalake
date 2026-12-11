---
item: 7.542.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror_conflict.py::test_a_list_saved_between_the_re_read_and_the_delete_stops_the_clear_and_keeps_both
digest: 741e48b16168e6f58864b9d0c9400b773ddf47cdcb6cb819fc33a28acd559b79
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3's delta mirrors a credential the deployment cleared since M2 (the "mirror" decision, 2026-12-10 09:15; TENETS.md D5 and D8: the delta follows a revocation).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror_conflict.py::test_a_list_saved_between_the_re_read_and_the_delete_stops_the_clear_and_keeps_both
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 45's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at bd180cd86.

## Break

A ConflictError at the delete's transaction is swallowed, so the clear goes on and deletes the credentials.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -4522,8 +4522,8 @@
     if row is not None:
         try:
             delete_configs(view, plugin, replaced=row, deleted_by=MIGRATION_ACTOR)
-        except ConflictError as error:
-            raise copier.FamilyDiffers(plugin) from error
+        except ConflictError:  # voc-eval break
+            pass
     delete_credentials(ssm, prefix, view.scope.ws, plugin)
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror_conflict.py F [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror_conflict.py:37: in test_a_list_saved_between_the_re_read_and_the_delete_stops_the_clear_and_keeps_both
E   AssertionError: assert (None, None) == ('plugin_diff..._reviews_ios')
E     
E     At index 0 diff: None != 'plugin_differs'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror_conflict.py::test_a_list_saved_between_the_re_read_and_the_delete_stops_the_clear_and_keeps_both
========================= 1 failed, 1 warning in 1.43s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror_conflict.py . [100%]
========================= 1 passed, 1 warning in 1.40s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror_conflict.py . [100%]
========================= 1 passed, 1 warning in 1.37s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror_conflict.py . [100%]
========================= 1 passed, 1 warning in 1.37s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A list saved between the re read and the delete stops the clear and keeps both.
- **Real path.** The real M3 delta's mirror clear (scripts/workspaces/migrate_copy.py) against moto's tables and SSM, the race made by a writer saving between the re-read and the delete; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a ConflictError at the delete's transaction is swallowed, so the clear goes on and deletes the credentials), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 45 as 7.542.00 (at bd180cd86, tree bb11cb15), the first record of this test. The Break, Red and Green above are this run's. Recorded for voc-eval3's share (its session was not running), on a break of voc-eval's of the rule the test pins.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.542.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.542.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
