---
item: 7.148.00
test: voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_every_reviewer_route_answers_the_link_gone_404_once_the_project_is_deleted[reply]
digest: 7e4522d9105a6569b6e6a8431f05abc4ef198496314e798e0b32ed3162cfc613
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

A privacy fix (P1, from a live check): a project's delete takes its review links with it (each recorded first, naming the project and a digest of the link, never the link's id), a reviewer's reply checks that the shared document still exists, and a link's create is refused once the project's delete has begun.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_every_reviewer_route_answers_the_link_gone_404_once_the_project_is_deleted[reply]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cccce378b, the carry's base.

## Break

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) Both halves of the fix undone together, as in the earlier record: the project's delete no longer sweeps its review links, and the reply route no longer checks the shared document.

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
index bab6c5cf2..9dec1990c 100644
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -1772,7 +1772,7 @@ def delete_project(project_id: str, *, workspace: WorkspaceScope | None,
     # The review links before any other sweep: a link outliving its project would still take a reviewer's reply into
     # the deleted series. Each link's audit row first, then its rows; then the series' comment threads (7.200.00),
     # before the documents that name a series go with the partition below.
-    _delete_project_review_links(project_id, project_key, actor, workspace=workspace)
+
     # Its links to lists and people in voc-participants (7.558.00): before ``deleted``, so a stopped delete's retry
     # reads them again.
     _delete_project_participant_links(participants, project_id, workspace=workspace)
diff --git a/voc-datalake/lambda/shared/document_review_routes.py b/voc-datalake/lambda/shared/document_review_routes.py
index d275ac711..65121207d 100644
--- a/voc-datalake/lambda/shared/document_review_routes.py
+++ b/voc-datalake/lambda/shared/document_review_routes.py
@@ -347,7 +347,7 @@ def reply_review_comment(share_id: str, comment_id: str):
     replies into the deleted series)."""
     viewer, share, workspace = _reviewer_writing(share_id)
     text = comments.validate_reply(json_object_body(app))
-    _review_document(share, workspace=workspace)
+
     thread = comments.get_thread(_table(), str(share['project_id']), str(share['series_id']), comment_id,
                                  workspace=workspace)
     if thread is None or not comments.is_reviewer_thread(thread, viewer.email):
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_every_reviewer_route_answers_the_link_gone_404_once_the_project_is_deleted[reply] _
voc-datalake/lambda/api/test/test_project_delete_review_links.py:87: in test_every_reviewer_route_answers_the_link_gone_404_once_the_project_is_deleted
    assert (response['statusCode'], answer) == (404, LINK_GONE)
E   AssertionError: assert (200, {'threa...on': 2, ...}}) == (404, {'succe... turned off'})
E     
E     At index 0 diff: 200 != 404
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-11 12:00:00,618+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='273665813894480'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='273665773979696'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='273665773980032'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='273665773980368'>","status_code":200,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,619+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='273665813894480'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='273665773980032'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='273665773980368'>","cpu_ms":13.4,"wall_ms":13.4,"cpu_pct_of_allocation":691.0,"workspace_id":"UNATTRIBUTED"}
{"_aws":{"Timestamp":1796990400619,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='273665813894480'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-11 12:00:00,631+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='273665813894480'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='273665773979696'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='273665773980032'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='273665773980368'>","status_code":200,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,631+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='273665813894480'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='273665773980032'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='273665773980368'>","cpu_ms":11.7,"wall_ms":11.7,"cpu_pct_of_allocation":691.0,"workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log setup ------------------------------
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-11 12:00:00,651+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='273665813894480'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='273665773979696'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='273665773980032'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='273665773980368'>","status_code":200,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,651+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='273665813894480'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='273665773980032'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='273665773980368'>","cpu_ms":9.5,"wall_ms":9.5,"cpu_pct_of_allocation":691.0,"workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_every_reviewer_route_answers_the_link_gone_404_once_the_project_is_deleted[reply]
============================== 1 failed in 0.74s ===============================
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

voc-datalake/lambda/api/test/test_project_delete_review_links.py .       [100%]

============================== 1 passed in 0.71s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_delete_review_links.py .       [100%]

============================== 1 passed in 0.69s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_delete_review_links.py .       [100%]

============================== 1 passed in 0.69s ===============================
```

## Reasons

- **Tests the item.** Once the project is deleted, the reply route through its link must answer the link-gone 404, as reading and commenting do.
- **Real path.** The projects API (`projects.delete_project`) and the reviewer routes run over the suite's moto table, the store edge; only the delete's S3 and voc-jobs sweeps are stubbed.
- **Not a tautology.** The expected statuses, answers and keys are literals of the test or rows read back from the table, not values the code under test computed.
- **Fails on the break.** With both halves of the fix undone, the reply is answered 200 (line 86); either half alone already refuses it.
- **Stable.** Green 3/3 after the restore (and its file, 17 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval2/1 on tree aa1cb7fd at e47b74861 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/102 on voc-lead's carry of 7.163.00 as 7.199.00 (tree cfad9b02, at 747e4d4af; this release moved the test's digest, or carried it): the same behaviour break; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval/103 on voc-lead's carry of 7.166.00 as 7.200.00 (tree bfe275fe, at cccce378b; this release moved the test's digest, or carried it): the same behaviour break; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: on the train at 3a35cad73: 7.324.00 (3h-S4 part 2, a project's delete in a workspace) and its landing fixes changed this test's file or a test module it imports, so its digest moved; its assertions are unchanged. Where the recorded break no longer applied as written (the code around it moved), the same change was made again on today's code, and the diff above is that one. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its Break's own changed lines refitted where only their context moved, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its Break's own changed lines refitted where only their context moved, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
