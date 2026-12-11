---
item: 7.200.00
test: voc-datalake/lambda/api/test/test_project_delete_threads.py::test_a_thread_of_a_live_project_with_no_meta_row_is_still_written
digest: a2ac3ade3c811dfd137f86f77598f8d5f2f5be37f5f3114cef911cdfe706db2a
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

A project's delete takes its documents' comment threads with it (TENETS.md D5, the owner's answer): after its review links, each series the project's documents name or the deployment's series registry lists is recorded once (`AUDIT#delete` kind `comment_series`, its ids and `threads_deleted`, no content), its comment partition deleted, then its registry row last. A deployment thread is put only in a transaction that checks the project has no delete begun, so no thread outlives its registry row (a conflict is tried again, up to 3 times). A one-off script sweeps what projects deleted before left: dry run by default, `--apply` in the delete's order, a project with no META fenced first and only with `--include-missing-meta`, every removal recorded once.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_delete_threads.py::test_a_thread_of_a_live_project_with_no_meta_row_is_still_written
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cccce378b, the carry's base.

## Break

The thread's project check also requires the project's META (`attribute_exists(pk) AND …`).

```diff
diff --git a/voc-datalake/lambda/shared/document_comments.py b/voc-datalake/lambda/shared/document_comments.py
index b439e9a6b..7fbecb543 100644
--- a/voc-datalake/lambda/shared/document_comments.py
+++ b/voc-datalake/lambda/shared/document_comments.py
@@ -276,7 +276,7 @@ def put_thread(table: Any, item: Mapping[str, Any], *, workspace: WorkspaceScope
     table_name = projects_table_name(table)
     entries = [
         {'ConditionCheck': {'TableName': table_name, 'Key': project_meta_key(project_id, workspace=workspace),
-                            'ConditionExpression': NO_DELETE_BEGUN,
+                            'ConditionExpression': 'attribute_exists(pk) AND ' + NO_DELETE_BEGUN,
                             'ExpressionAttributeNames': dict(PROJECT_WRITABLE_ATTRIBUTE_NAMES),
                             'ExpressionAttributeValues': dict(PROJECT_WRITABLE_ATTRIBUTE_VALUES)}},
     ]
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
______ test_a_thread_of_a_live_project_with_no_meta_row_is_still_written _______
voc-datalake/lambda/api/test/test_project_delete_threads.py:230: in test_a_thread_of_a_live_project_with_no_meta_row_is_still_written
    assert (answer, rows) == ('written', ['C#'])
E   AssertionError: assert (NotFoundErro...t found'), []) == ('written', ['C#'])
E     
E     At index 0 diff: NotFoundError('Project not found') != 'written'
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_project_delete_threads.py::test_a_thread_of_a_live_project_with_no_meta_row_is_still_written
============================== 1 failed in 0.76s ===============================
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

voc-datalake/lambda/api/test/test_project_delete_threads.py .            [100%]

============================== 1 passed in 0.70s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_delete_threads.py .            [100%]

============================== 1 passed in 0.71s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_delete_threads.py .            [100%]

============================== 1 passed in 0.70s ===============================
```

## Reasons

- **Tests the item.** A thread of a live project with no META row is still written (the check is the fence alone).
- **Real path.** The real `put_thread` over the suite's moto projects table; only the transaction call is wrapped where the test says.
- **Not a tautology.** The expected rows, counts, records and lines are literals of the test, not values the code under test computed.
- **Fails on the break.** With the check also requiring the project's META, the put is refused, and the answer is the NotFoundError, not 'written' (the test's assertion).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/71 after the first round's REJECT (its .reject-1.md: red only by the NotFoundError raised before the assertion): the test now takes the put's answer and asserts it with the rows, and the same break is red at that comparison (Red above), then green 3/3.
- **Judged again** by voc-eval/103 on voc-lead's carry of 7.166.00 as 7.200.00 (tree bfe275fe, at cccce378b; this release moved the test's digest, or carried it): the same behaviour break; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: on the train at 3a35cad73: 7.324.00 (3h-S4 part 2, a project's delete in a workspace) and its landing fixes changed this test's file or a test module it imports, so its digest moved; its assertions are unchanged. Where the recorded break no longer applied as written (the code around it moved), the same change was made again on today's code, and the diff above is that one. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
