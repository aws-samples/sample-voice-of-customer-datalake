---
item: 7.201.00
test: voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py::TestStartProjectDeletion::test_a_finished_meta_is_answered_after_one_try
digest: dfe3d409f218156a38b31e0a1950c14a5eb74d57e843d7ef294813d03dbca4fa
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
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

A retry of a stopped project delete can no longer set a delete another run finished back to `deleting`: the fence's mark refuses a `deleted` META, `_start_project_deletion` then answers the finished META, and `delete_project` takes the finished delete's path with it (its row is the finishing run's, so nothing more is written or swept).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py::TestStartProjectDeletion::test_a_finished_meta_is_answered_after_one_try
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 29b53bc5b, the carry's base.

## Break

A finished META read after both writes were refused is answered as None (no delete finished), so the caller goes on as a fresh delete.

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -1404,7 +1404,7 @@
         # Both refused: a META is there now. A finished one is answered; any other raced into existence: try again.
         meta = projects_table.get_item(Key=meta_key, ConsistentRead=True).get('Item') or {}
         if meta.get('status') == PROJECT_DELETED_STATUS:
-            return meta
+            return None
     raise ServiceError('Could not establish the project deletion fence. Please retry.')
 
 
```

## Red

```
E   AssertionError: assert None == {'pk': 'PROJECT#proj_1', 'sk': 'META', 'status': 'deleted'}
E    +  where None = <function _start_project_deletion at 0xe5912aed8720>('proj_1', {'pk': 'PROJECT#proj_1', 'sk': 'META'}, 'NOW')
E    +    where <function _start_project_deletion at 0xe5912aed8720> = projects._start_project_deletion
E    +    and   {'pk': 'PROJECT#proj_1', 'sk': 'META'} = <api.test.test_projects_mutation_1_1265.TestStartProjectDeletion object at 0xe5912b0b6350>.META_KEY
FAILED <scratch>/voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py::TestStartProjectDeletion::test_a_finished_meta_is_answered_after_one_try
============================== 1 failed in 0.67s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py::TestStartProjectDeletion::test_a_finished_meta_is_answered_after_one_try
============================== 1 passed in 0.55s ===============================
```

```
============================== 1 passed in 0.70s ===============================
```

```
============================== 1 passed in 0.52s ===============================
```

## Reasons

- **Tests the item.** When the mark and the marker are both refused and the META now read is finished, that META is answered after one try, with one read.
- **Real path.** The real `_start_project_deletion` over a recording table client, its answers set as the test says.
- **Not a tautology.** The expected statuses, times, answers and call counts are literals of the test, not values the code under test computed.
- **Fails on the break.** With the finished META answered as None, the comparison with it fails (line 1142).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/135 on voc-lead's carry of voc-mp-e's d7ba9cf58 as 7.227.00 (tree fe1b71ec, at 29b53bc5b): its file moved its helpers into the shared test modules (api/test/workspace_route_cases.py, jobs/test/workspace_stores.py) or the guard's ratchet moved, which moved its digest; this test's own body is unchanged (or calls the moved helper by its new name). The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
