---
item: 7.541.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py::test_a_deleted_projects_link_and_its_registry_row_go_each_with_its_tombstone[past-ttl]
digest: ffb0b7635c754733b9e162d1579495e38f1f3a192162a697d7744db9a6241825
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
sha: 90e5b3a68
tree: 054bc08940babfcf88ac8e2c3c2bfb9d2764de35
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py::test_a_deleted_projects_link_and_its_registry_row_go_each_with_its_tombstone[past-ttl]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 41's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e95dcaafd.

## Break

a link of a deleted project past its ttl is taken for an expiry, its copy gone with no tombstone, because the ttl is read before the project's state

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3660,10 +3660,10 @@
             return DELETED
     elif pk.startswith(SHARE_PK_PREFIX) and sk == SHARE_SK:
         state = _project_state(store, copy)
+        if _ttl_passed(copy, at):  # voc-eval break
+            return EXPIRED
         if state == PROJECT_DELETED_STATUS:
             return DELETED
-        if _ttl_passed(copy, at):
-            return EXPIRED
     else:  # M2 copies no other row of the family (migration_links.py ``check_row``)
         state = None
     return PROJECT_DELETING if state == PROJECT_DELETING_STATE else NOT_A_ROUTE
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py F   [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py:95: in test_a_deleted_projects_link_and_its_registry_row_go_each_with_its_tombstone
E   AssertionError: assert ('ready', 'ap...ocshares': 1}) == ('ready', 'ap...ares': 2}, {})
E     
E     At index 2 diff: {'docshares': 1} != {'docshares': 2}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py::test_a_deleted_projects_link_and_its_registry_row_go_each_with_its_tombstone[past-ttl]
========================= 1 failed, 1 warning in 1.17s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py .   [100%]
========================= 1 passed, 1 warning in 1.24s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py .   [100%]
========================= 1 passed, 1 warning in 1.21s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py .   [100%]
========================= 1 passed, 1 warning in 1.17s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A deleted projects link and its registry row go each with its tombstone.
- **Real path.** The real M3 delta (scripts/workspaces/migrate_copy.py) against moto's tables, the deployment's project read as the deployment holds it; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a link of a deleted project past its ttl is taken for an expiry, its copy gone with no tombstone, because the ttl is read before the project's state), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 41 as 7.541.00 (at e95dcaafd, tree 4034907d), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 42 (at 90e5b3a68) as 7.541.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
