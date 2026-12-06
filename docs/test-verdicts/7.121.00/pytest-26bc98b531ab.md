---
item: 7.121.00
test: voc-datalake/lambda/api/test/test_persona_grounding_workspace.py::test_another_workspaces_header_gets_the_404_of_no_workspace_before_any_read[pack]
digest: 6aae69ec1faa3606efb1f2100e926a7832ed307122c1bb37b6f8d1c3a85bf757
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

The personas' evidence (the pack, its freshness and the refresh) takes the request's workspace through 7.103.00's seam (3h-S3c part 2): with the seam on, a workspace's pack quotes only its own reviews, follows its own project's filters and its own copy of a cited review, its freshness counts only its own reviews, a refresh writes only its own persona, and another workspace's member or a non-member gets the one 404 before any read. With the seam off, as in every deployment until the flip, everything is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_persona_grounding_workspace.py::test_another_workspaces_header_gets_the_404_of_no_workspace_before_any_read[pack]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.
of the change (tree 0c65aa10 on 6df974e61, `git show :PATH`), on Python 3.15.2. The author's tree was not edited.

## Break

A workspace's `_load` no longer refuses a caller who is not its member before the workspace row is read.

```diff
diff --git a/voc-datalake/lambda/shared/workspace.py b/voc-datalake/lambda/shared/workspace.py
--- a/voc-datalake/lambda/shared/workspace.py
+++ b/voc-datalake/lambda/shared/workspace.py
@@ -258,10 +258,7 @@
     # Decision 2: a platform admin enters with full admin rights, a member with a lower role too (audited). The
     # token's group makes the caller a candidate; the live check decides (a revoked or disabled one is not).
     enters_as_platform_admin = elevation_candidate and role != 'admin' and confirm_platform_admin(event)
-    if role is None and not enters_as_platform_admin:
-        # Answered before the workspace row is read: a non-member costs the same one read whether or not the
-        # workspace exists, so neither the answer nor its timing confirms another team's workspace.
-        raise NotFoundError(NOT_FOUND)
+
     meta = consistent_row(table, ws_key(ws), 'META', META_READ_ATTRIBUTES)
     if meta.get('status') != ACTIVE:
         raise NotFoundError(NOT_FOUND)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_another_workspaces_header_gets_the_404_of_no_workspace_before_any_read[pack] _
voc-datalake/lambda/api/test/test_persona_grounding_workspace.py:161: in test_another_workspaces_header_gets_the_404_of_no_workspace_before_any_read
    _assert_the_404_of_no_workspace_before_any_read(world, name, ED, WS_B)
voc-datalake/lambda/api/test/test_persona_grounding_workspace.py:154: in _assert_the_404_of_no_workspace_before_any_read
    assert answers == {True}
E   assert {False, True} == {True}
E     
E     Extra items in the left set:
E     False
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"answer:442","message":"Not found: Project not found","timestamp":"2026-12-06 12:00:00,684+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='277202133739776'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='277202133743136'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='277202133743808'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='277202133744144'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-06 12:00:00,685+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='277202133739776'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='277202133743136'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='277202133743808'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='277202133744144'>","status_code":404,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,685+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='277202133739776'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='277202133743808'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='277202133744144'>","cpu_ms":5.9,"wall_ms":5.9,"cpu_pct_of_allocation":690.9,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
{"_aws":{"Timestamp":1796558400686,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='277202133739776'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"answer:442","message":"Not found: Workspace not found","timestamp":"2026-12-06 12:00:00,688+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='277202133739776'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='277202133743136'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='277202133743808'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='277202133744144'>","workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-06 12:00:00,688+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='277202133739776'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='277202133743136'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='277202133743808'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='277202133744144'>","status_code":404,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,688+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='277202133739776'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='277202133743808'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='277202133744144'>","cpu_ms":2.4,"wall_ms":2.4,"cpu_pct_of_allocation":690.7,"workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:api.py:442 Not found: Project not found
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:api.py:442 Not found: Workspace not found
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_persona_grounding_workspace.py::test_another_workspaces_header_gets_the_404_of_no_workspace_before_any_read[pack]
============================== 1 failed in 0.79s ===============================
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

voc-datalake/lambda/api/test/test_persona_grounding_workspace.py .       [100%]

============================== 1 passed in 0.79s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_persona_grounding_workspace.py .       [100%]

============================== 1 passed in 0.78s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_persona_grounding_workspace.py .       [100%]

============================== 1 passed in 0.76s ===============================
```

## Reasons

- **Tests the item.** A's editor naming B, where they are no member, must get exactly the one 404 of a workspace id that names no workspace, before any read. Broken, the answers are no longer all that one (line 161).
- **Real path.** The projects API's grounding routes run end to end through the seam, the workspace resolver, the
  project gate and `shared/persona_grounding.py` over a moto table (the store edge, with each scope's own persona and
  reviews); the seam's `RESOLVE` is turned on by the fixture (off in the seam-off case), as the flip will.
- **Not a tautology.** The texts, counts and rows asserted are the fixture's literals or rows read back from the table.
- **Stable.** Green 3/3 after the restore (and the whole file, 22 passed, before the breaks); moto, no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded.** Moved to 328e8c631 (tree ab7912ea) when this release was carried onto origin: its test file, the suite it imports and every product file of the break are byte-identical to the tree judged (0c65aa10), so the break, the red and the greens above stand.
- **Re-recorded** by voc-eval/127 on voc-lead's carry of voc-mp-e's c81839e23 as 7.220.00 (tree 88ca6bd6, at 24f3a1e74): its file or one it imports changed (S8-4's suites and fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/220 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 8aeb3bca, at 2c21dbb4c): its file or one it imports changed (the projects' switch: the request scope and its fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/221 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 70fee7cb, at 2c21dbb4c): its file or one it imports changed (the projects' switch and its landing fix: the request scope, its refusal's sentence and fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 3ae5d0e2 at bd21202f1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/231 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 3a35cad73): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
