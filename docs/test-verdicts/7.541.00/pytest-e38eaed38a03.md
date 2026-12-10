---
item: 7.541.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py::test_a_link_gone_before_its_ttl_of_a_project_not_deleted_stops_m3_and_deletes_nothing[live]
digest: 363d4243f0a42acf8d5713c03ee24701600906ceaadc64e7c23e903832666974
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
sha: e95dcaafd
tree: 4034907de5b3e6d5f5af6726b802980e64e93a5b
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py::test_a_link_gone_before_its_ttl_of_a_project_not_deleted_stops_m3_and_deletes_nothing[live]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 41's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e95dcaafd.

## Break

the walk counts only a delete under way as a stop, so a gone link or registry row no route deletes is left to the apply

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3482,7 +3482,7 @@
                 counted = f'{family}{CHUNKS_KEPT}'
             if family == PERSONA_LIBRARY and _library_persona(copy[copier.MIGRATED_FROM]) is None:
                 counted = f'{family}{NOT_A_PERSONA}'
-            if family == DOCSHARES and (stop := _docshare_gone(store, copy, at)) in (NOT_A_ROUTE, PROJECT_DELETING):
+            if family == DOCSHARES and (stop := _docshare_gone(store, copy, at)) in (PROJECT_DELETING,):  # voc-eval break
                 counted = f'{family}{stop}'
             gone[counted] = gone.get(counted, 0) + 1
     return read
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py F   [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py:135: in test_a_link_gone_before_its_ttl_of_a_project_not_deleted_stops_m3_and_deletes_nothing
voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py:87: in _stops_m3_keeping_both
E   AssertionError: assert ('refused', '...e_gone', None) == ('refused', '..._a_route': 1})
E     
E     At index 2 diff: None != {'docshares#not_a_route': 1}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py::test_a_link_gone_before_its_ttl_of_a_project_not_deleted_stops_m3_and_deletes_nothing[live]
========================= 1 failed, 1 warning in 1.06s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py .   [100%]
========================= 1 passed, 1 warning in 1.05s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py .   [100%]
========================= 1 passed, 1 warning in 1.01s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py .   [100%]
========================= 1 passed, 1 warning in 1.01s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A link gone before its ttl of a project not deleted stops m3 and deletes nothing.
- **Real path.** The real M3 delta (scripts/workspaces/migrate_copy.py) against moto's tables, the deployment's project read as the deployment holds it; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the walk counts only a delete under way as a stop, so a gone link or registry row no route deletes is left to the apply), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 41 as 7.541.00 (at e95dcaafd, tree 4034907d), the first record of this test. The Break, Red and Green above are this run's.
