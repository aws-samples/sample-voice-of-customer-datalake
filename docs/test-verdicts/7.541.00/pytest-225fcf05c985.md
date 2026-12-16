---
item: 7.541.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_nothing_expires_while_any_gone_source_stops_m3[voc-projects-key0-delta_source_gone]
digest: 67e503bb2388f472ba8ef965bdaa563758b70e67387224203ff615568b2074e1
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_nothing_expires_while_any_gone_source_stops_m3[voc-projects-key0-delta_source_gone]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 41's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e95dcaafd.

## Break

the walk counts only a delete under way as a stop, so a gone link or registry row no route deletes is left to the apply

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3901,7 +3901,7 @@
                 counted = f'{family}{CHUNKS_KEPT}'
             if family == PERSONA_LIBRARY and _library_persona(copy[copier.MIGRATED_FROM]) is None:
                 counted = f'{family}{NOT_A_PERSONA}'
-            if family == DOCSHARES and (stop := _docshare_gone(store, copy, at)) in (NOT_A_ROUTE, PROJECT_DELETING):
+            if family == DOCSHARES and (stop := _docshare_gone(store, copy, at)) in (PROJECT_DELETING,):  # voc-eval break
                 counted = f'{family}{stop}'
             if family == PROJECTS and (stop := _project_row_gone(store, table, copy)) in (NOT_A_ROUTE,
                                                                                           PROJECT_DELETING):
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py F        [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py:581: in test_nothing_expires_while_any_gone_source_stops_m3
E   AssertionError: assert False
E    +  where False = _held(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xf27881829c70>, meta=<function store_fo...r'), 'voc-watermarks': dynamodb.Table(name='voc-watermarks'), 'voc-aggregates': dynamodb.Table(name='voc-aggregates')}), {'pk': 'CIRCUIT#webscraper', 'sk': 'TRIPPED'})
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_nothing_expires_while_any_gone_source_stops_m3[voc-projects-key0-delta_source_gone]
========================= 1 failed, 1 warning in 1.32s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]
========================= 1 passed, 1 warning in 1.17s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]
========================= 1 passed, 1 warning in 1.20s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]
========================= 1 passed, 1 warning in 1.23s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Nothing expires while any gone source stops m3.
- **Real path.** The real M3 delta (scripts/workspaces/migrate_copy.py) against moto's tables, the deployment's project read as the deployment holds it; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the walk counts only a delete under way as a stop, so a gone link or registry row no route deletes is left to the apply), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 41 as 7.541.00 (at e95dcaafd, tree 4034907d), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 42 (at 90e5b3a68) as 7.541.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.541.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.541.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
