---
item: 7.199.00
test: voc-datalake/lambda/api/test/test_project_delete_audit_row.py::test_an_older_deletes_row_counts_only_for_its_own_project[this-projects-row]
digest: e37e2687358db60bc9f2ded4035577ed79d39a9820ff35d61a7a9489dfee39fa
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: 6e618332404fe6075bbf1cbcaf2d8f9117084e8f
tree: 789524e2c5e9696aa921bf2064c0fa79ab2568e9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A project's delete writes its one `AUDIT#delete` row (`project#<id>`, `record_delete_once`) at the decision, right after the fence and before any sweep, so a delete that cannot write it deletes nothing and one that stops later keeps the first actor. A deployment admin's retry of a finished delete with no row writes only that row, labelled late (`deleted_at` the META's in UTC, `recorded_at` the retry's, the retrying admin the actor); with the row there it writes nothing and the route answers 404. An older `<iso>#<uuid>` row is found in a window around the META's `deleted_at`. No other route, nor the owner, reaches a finished delete.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_project_delete_audit_row.py::test_an_older_deletes_row_counts_only_for_its_own_project[this-projects-row]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 747e4d4af, the carry's base.

## Break

An older delete's `<iso>#<uuid>` row is never looked for.

```diff
diff --git a/voc-datalake/lambda/shared/project_delete_record.py b/voc-datalake/lambda/shared/project_delete_record.py
index e8594c415..9c3172622 100644
--- a/voc-datalake/lambda/shared/project_delete_record.py
+++ b/voc-datalake/lambda/shared/project_delete_record.py
@@ -82,7 +82,7 @@ def project_delete_recorded(table: Any, project_id: str, meta: Mapping[str, Any]
         'ConsistentRead': True,
         'FilterExpression': Attr('kind').eq('project') & Attr('target.project_id').eq(project_id)
         & Attr('target.workspace').not_exists()})
-    return next(iter(older), None) is not None
+    return False
 
 
 def project_record_id(project_id: str, *, workspace: WorkspaceScope | None) -> str:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_an_older_deletes_row_counts_only_for_its_own_project[this-projects-row] _
voc-datalake/lambda/api/test/test_project_delete_audit_row.py:106: in test_an_older_deletes_row_counts_only_for_its_own_project
    assert _delete(ADMIN) == {'success': True, 'recorded': not older_row_counts}
E   AssertionError: assert {'success': T...corded': True} == {'success': T...orded': False}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'recorded': True} != {'recorded': False}
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"_record_a_finished_delete:1685","message":"Recorded a finished project delete that had no audit row","timestamp":"2026-12-11 12:00:00,786+0000","service":"test-voc-api","project_id":"p1","workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:projects.py:1685 Recorded a finished project delete that had no audit row
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_project_delete_audit_row.py::test_an_older_deletes_row_counts_only_for_its_own_project[this-projects-row]
============================== 1 failed in 0.91s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_delete_audit_row.py .          [100%]

============================== 1 passed in 0.84s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_delete_audit_row.py .          [100%]

============================== 1 passed in 0.87s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_delete_audit_row.py .          [100%]

============================== 1 passed in 0.94s ===============================
```

## Reasons

- **Tests the item.** A delete from before 7.163.00, whose row sits under a timestamped key, is found as recorded: no second row.
- **Real path.** The real `delete_project` over the suite's moto projects table, the store edge; only a write is made to fail where the test says.
- **Not a tautology.** The expected rows, actors, reasons, statuses and answers are literals of the test, not values the code under test computed.
- **Fails on the break.** With the older row not looked for, a late row is written beside it (line 105).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** (voc-eval/62, tree 5782bd2e: an imported test suite changed, so the digest moved): the same break (voc-datalake/lambda/api/projects.py) red at line 105, green 3/3 (0.82, 0.78, 0.82 s).
- **Judged again** by voc-eval/102 on voc-lead's carry of 7.163.00 as 7.199.00 (tree cfad9b02, at 747e4d4af; this release moved the test's digest, or carried it): the same behaviour break; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: on the train at 3a35cad73: 7.324.00 (3h-S4 part 2, a project's delete in a workspace) and its landing fixes changed this test's file or a test module it imports, so its digest moved; its assertions are unchanged. Where the recorded break no longer applied as written (the code around it moved), the same change was made again on today's code, and the diff above is that one. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
