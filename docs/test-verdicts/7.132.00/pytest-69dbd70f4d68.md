---
item: 7.132.00
test: voc-datalake/lambda/api/test/test_review_links_workspace.py::test_a_revoke_turns_off_its_own_workspaces_link_only
digest: a08b6797dfe6584933f30bda8fc89531ca7fe496f8484be6b30c43fedcbed401
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: 43aa2230cf21bc254688b50abdda96355a069c94
tree: 04d61e96e75ad613745f44188aa8cc567cdd763e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A document's review link and its reviewers take the request's workspace (3h-S5 part 2): with the seam on, a member makes, reads and revokes the link of their workspace's document there only (the deployment keeps a routing row naming the workspace); a reviewer opening a workspace's link reads and comments on that workspace's document only, and only while the workspace is active; a link of a workspace being deleted is gone before its row is read; the board's sign-up trigger admits a workspace link's audience only while the workspace is active, reading the link from that workspace. With the seam off, as in every deployment until the flip, every link is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_review_links_workspace.py::test_a_revoke_turns_off_its_own_workspaces_link_only
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.
voc-mp-i's working tree (the change unstaged on c9f771fc1; the `tree` above is that index's, since nothing was staged),
on Python 3.15.2. Recorded at 6f8c7adfb as the author asked. The author's tree was not edited.

## Break

The revoke turns off a link in the deployment's scope again (the revoke's `workspace=None`).

```diff
diff --git a/voc-datalake/lambda/shared/document_review_routes.py b/voc-datalake/lambda/shared/document_review_routes.py
--- a/voc-datalake/lambda/shared/document_review_routes.py
+++ b/voc-datalake/lambda/shared/document_review_routes.py
@@ -259,7 +259,7 @@
     workspace = _project_scope()
     _, series = _series(project_id, document_id, workspace=workspace)
     revoked = document_share.revoke_share(_table(), project_id, series['series_id'], _member_author()['name'],
-                                          workspace=workspace)
+                                          workspace=None)
     return {'success': True, 'revoked': revoked}
 
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_____________ test_a_revoke_turns_off_its_own_workspaces_link_only _____________
voc-datalake/lambda/api/test/test_review_links_workspace.py:146: in test_a_revoke_turns_off_its_own_workspaces_link_only
    assert _share(world, 'DELETE', ED, P_A, WS_A) == (200, {'success': True, 'revoked': True})
E   AssertionError: assert (200, {'succe...oked': False}) == (200, {'succe...voked': True})
E     
E     At index 1 diff: {'success': True, 'revoked': False} != {'success': True, 'revoked': True}
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-06 12:00:00,673+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='250181906579536'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='250181866892528'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='250181866888832'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='250181866887824'>","status_code":200,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,674+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='250181906579536'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='250181866888832'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='250181866887824'>","cpu_ms":15.4,"wall_ms":15.4,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
{"_aws":{"Timestamp":1796558400674,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='250181906579536'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-06 12:00:00,687+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='250181906579536'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='250181866892528'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='250181866888832'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='250181866887824'>","status_code":200,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,687+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='250181906579536'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='250181866888832'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='250181866887824'>","cpu_ms":13.1,"wall_ms":13.1,"cpu_pct_of_allocation":690.9,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-06 12:00:00,697+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='250181906579536'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='250181866892528'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='250181866888832'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='250181866887824'>","status_code":200,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,697+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='250181906579536'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='250181866888832'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='250181866887824'>","cpu_ms":9.4,"wall_ms":9.4,"cpu_pct_of_allocation":690.9,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_review_links_workspace.py::test_a_revoke_turns_off_its_own_workspaces_link_only
============================== 1 failed in 0.80s ===============================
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

voc-datalake/lambda/api/test/test_review_links_workspace.py .            [100%]

============================== 1 passed in 0.74s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_review_links_workspace.py .            [100%]

============================== 1 passed in 0.77s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_review_links_workspace.py .            [100%]

============================== 1 passed in 0.76s ===============================
```

## Reasons

- **Tests the item.** B's and A's links of the same document id: A's revoke must turn off A's link only. Broken, nothing of A's is revoked (line 145).
- **Real path.** The routes run end to end over a moto table (the store edge), the seam's `RESOLVE` turned on by the
  fixture; the trigger runs its handler over moto tables; the key test compares the product's own functions.
- **Not a tautology.** Statuses, keys and rows are literals or read back from the tables.
- **Stable.** Green 3/3 after the restore (and the seven suites of this change, 200 passed, before the breaks); no
  clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/220 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 8aeb3bca, at 2c21dbb4c): its file or one it imports changed (the projects' switch: the request scope and its fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/221 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 70fee7cb, at 2c21dbb4c): its file or one it imports changed (the projects' switch and its landing fix: the request scope, its refusal's sentence and fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 3ae5d0e2 at bd21202f1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/231 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 3a35cad73): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
