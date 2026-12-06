---
item: 7.129.00
test: voc-datalake/lambda/api/test/test_comment_routes_workspace.py::test_a_workspace_viewer_reads_the_threads_and_marks_none_nor_deletes_anothers
digest: 0a2ae11f711190f7901a9dffd9c2e873b86e04d5ab4e91721eb788bf890d0a4d
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: f7af9095dcfea897c690ac27b7a7d72b712d6a08
tree: 6ec8e31ed274884e8345cae6bdb1d0e40d8efa92
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A document's comment threads take the request's workspace through 7.103.00's seam (3h-S5 part 1): with the seam on, a member lists, opens, replies on, reopens and deletes the threads of their workspace's document only, never the deployment's or another workspace's of the same ids; a thread delete's record names the workspace; a workspace viewer reads the threads but changes nobody else's; the review link's routes stay refused in a workspace until part 2. With the seam off, as in every deployment until the flip, everything is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_comment_routes_workspace.py::test_a_workspace_viewer_reads_the_threads_and_marks_none_nor_deletes_anothers
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.
with the change copied in from voc-mp-i's working tree, where the author left it unstaged: its 16 files, among them
`test_comment_routes_workspace.py` (sha256 11c35dbe516955f1...), `document_review_routes.py` (d600a7597799...),
`projects_handler.py` (386d2caecd7f...) and `project_access.py` (52f05ded13a7...). The `tree` above is therefore the
base's (nothing was staged); the change is named by those files. Recorded at 6f8c7adfb as voc-lead asked. Python
3.15.2. The author's tree was not edited.

## Break

The workspace's viewer role no longer caps a caller's project role (`_workspace_role` returns the project's).

```diff
diff --git a/voc-datalake/lambda/shared/project_access.py b/voc-datalake/lambda/shared/project_access.py
--- a/voc-datalake/lambda/shared/project_access.py
+++ b/voc-datalake/lambda/shared/project_access.py
@@ -572,7 +572,7 @@
         role = ROLE_EDITOR
     if role is None:
         role = _member_role(meta, caller)
-    return ROLE_VIEWER if role and workspace_role == ROLE_VIEWER else role
+    return role
 
 
 def public_owner(meta: Mapping[str, Any]) -> dict[str, str] | None:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_workspace_viewer_reads_the_threads_and_marks_none_nor_deletes_anothers _
voc-datalake/lambda/api/test/test_comment_routes_workspace.py:280: in test_a_workspace_viewer_reads_the_threads_and_marks_none_nor_deletes_anothers
    assert _call(world, 'addressed', VI, P_A, WS_A)[0] == 403
E   assert 200 == 403
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"lambda_handler:6097","message":"Returning response","timestamp":"2026-12-05 12:00:00,702+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='275229716896736'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='275229716895728'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='275229716905472'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='275229716902112'>","status_code":200,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,703+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='275229716896736'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='275229716905472'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='275229716902112'>","cpu_ms":16.1,"wall_ms":16.1,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796472000704,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='275229716896736'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"lambda_handler:6097","message":"Returning response","timestamp":"2026-12-05 12:00:00,719+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='275229716896736'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='275229716895728'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='275229716905472'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='275229716902112'>","status_code":200,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,719+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='275229716896736'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='275229716905472'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='275229716902112'>","cpu_ms":15.0,"wall_ms":15.0,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:projects_handler.py:6097 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:projects_handler.py:6097 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_comment_routes_workspace.py::test_a_workspace_viewer_reads_the_threads_and_marks_none_nor_deletes_anothers
============================== 1 failed in 0.82s ===============================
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

voc-datalake/lambda/api/test/test_comment_routes_workspace.py .          [100%]

============================== 1 passed in 0.79s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_comment_routes_workspace.py .          [100%]

============================== 1 passed in 0.80s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_comment_routes_workspace.py .          [100%]

============================== 1 passed in 0.81s ===============================
```

## Reasons

- **Tests the item.** A's viewer (an editor on A's project's members map) reads A's threads but resolves, marks and deletes nobody else's (403). Broken, the viewer's change goes through (line 280).
- **Real path.** The projects API runs end to end through the seam, the
  workspace resolver and the project gate over a moto table (the store edge), each scope with its own document and threads of the same ids; the
  seam's `RESOLVE` is turned on by the fixture (off in the seam-off cases), as the flip will.
- **Not a tautology.** Statuses, texts and keys are literals or rows read back from the table.
- **Stable.** Green 3/3 after the restore (and the whole file, 44 passed, before the breaks); moto, no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/127 on voc-lead's carry of voc-mp-e's c81839e23 as 7.220.00 (tree 88ca6bd6, at 24f3a1e74): its file or one it imports changed (S8-4's suites and fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/220 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 8aeb3bca, at 2c21dbb4c): its file or one it imports changed (the projects' switch: the request scope and its fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/221 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 70fee7cb, at 2c21dbb4c): its file or one it imports changed (the projects' switch and its landing fix: the request scope, its refusal's sentence and fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 3ae5d0e2 at bd21202f1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/231 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 3a35cad73): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
