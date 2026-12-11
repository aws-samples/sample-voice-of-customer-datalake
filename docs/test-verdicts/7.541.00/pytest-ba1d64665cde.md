---
item: 7.541.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py::test_a_row_at_the_links_key_that_is_not_its_copy_stops_the_registry_rows_delete[another-project]
digest: 64727cf287334258e3ac4eb5515e7f69e85302d02c298035353e5e4b3b72b00a
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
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

3h-M3, slice M3-3b part 3b-5: M3's delta for the review links (docshares)

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py::test_a_row_at_the_links_key_that_is_not_its_copy_stops_the_registry_rows_delete[another-project]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 41's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e95dcaafd.

## Break

a registry row's link copy is taken as the migration's copy even when it names another project

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -4103,8 +4103,7 @@
     there = store.read_copy(table, {**link, 'pk': copier.default_prefix(ws) + link['pk']})
     if there is None:
         return False, set()
-    if (copier.MIGRATED_AT not in there or there.get(copier.MIGRATED_FROM) != link
-            or there.get('project_id') != copy.get('project_id')):
+    if (copier.MIGRATED_AT not in there or there.get(copier.MIGRATED_FROM) != link):  # voc-eval break
         raise copier.FamilyDiffers(DOCSHARES)  # a row at the link's key that is not the migration's copy of it
     held()
     _delete_gone_copy(store, ws, table, DOCSHARES, there, run, expired=False)  # its project's delete took it
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py F   [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py:177: in test_a_row_at_the_links_key_that_is_not_its_copy_stops_the_registry_rows_delete
E   AssertionError: assert ('ready', None, None) == ('refused', '..., 'docshares')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py::test_a_row_at_the_links_key_that_is_not_its_copy_stops_the_registry_rows_delete[another-project]
========================= 1 failed, 1 warning in 1.20s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py .   [100%]
========================= 1 passed, 1 warning in 1.14s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py .   [100%]
========================= 1 passed, 1 warning in 1.19s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py .   [100%]
========================= 1 passed, 1 warning in 1.14s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A row at the links key that is not its copy stops the registry rows delete.
- **Real path.** The real M3 delta (scripts/workspaces/migrate_copy.py) against moto's tables, the deployment's project read as the deployment holds it; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a registry row's link copy is taken as the migration's copy even when it names another project), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 41 as 7.541.00 (at e95dcaafd, tree 4034907d), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 42 (at 90e5b3a68) as 7.541.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.541.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.541.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
