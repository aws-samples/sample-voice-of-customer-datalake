---
item: 7.297.00
test: voc-datalake/lambda/api/test/test_prototype_pins_workspace.py::test_another_workspaces_member_gets_a_missing_projects_404_for_a_pin[reply]
digest: a1ec1eaf678fa27306d96504ba036d42ad9449eb929bff1d2808443f0281d478
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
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

A prototype's pins take their workspace (3h-S7, part 1; behind 7.294.00's projects' switch): in a workspace the seven pin routes list, group, reply to and move the workspace's own pins only (a pin only another scope holds cannot be moved there), and with the switch off every pin route acts on the deployment's pins as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_prototype_pins_workspace.py::test_another_workspaces_member_gets_a_missing_projects_404_for_a_pin[reply]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at dd26f0997, the carry's HEAD (it descends from each item's parent).

## Break

A pin's reply route is left out of the threaded pin routes (so in a workspace it answers the not-yet 409).

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -401,7 +401,7 @@
 #: moves read the prototype's row in the request's scope's project and its pins in that scope's own pin partitions
 #: in voc-aggregates (``WS#{ws}#PINS#{form_id}``, shared/prototype_pins.py ``pins_pk``).
 PIN_ROUTES: Final = frozenset({
-    ('GET', f'{_PROTO}/pins'), ('GET', f'{_PROTO}/feedback'), ('POST', f'{_PROTO}/pins/<pin_id>/replies'),
+    ('GET', f'{_PROTO}/pins'), ('GET', f'{_PROTO}/feedback'),
     ('POST', f'{_PROTO}/pins/<pin_id>/resolve'), ('POST', f'{_PROTO}/pins/<pin_id>/reopen'),
     ('POST', f'{_PROTO}/pins/addressed'), ('POST', f'{_PROTO}/pins/resolve'),
 })
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_another_workspaces_member_gets_a_missing_projects_404_for_a_pin[reply] __
voc-datalake/lambda/api/test/test_prototype_pins_workspace.py:153: in test_another_workspaces_member_gets_a_missing_projects_404_for_a_pin
    assert refused[0] == 404
E   assert 409 == 404
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"answer:442","message":"Conflict error: The projects route POST /projects/<project_id>/prototypes/<document_id>/pins/<pin_id>/replies is not available inside a workspace yet: it comes with a later release.","timestamp":"2026-12-05 12:00:00,690+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='257322703124000'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='257322699423824'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='257322699424160'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='257322699424496'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
{"level":"INFO","location":"lambda_handler:6097","message":"Returning response","timestamp":"2026-12-05 12:00:00,690+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='257322703124000'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='257322699423824'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='257322699424160'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='257322699424496'>","status_code":409,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,691+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='257322703124000'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='257322699424160'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='257322699424496'>","cpu_ms":6.2,"wall_ms":6.2,"cpu_pct_of_allocation":690.9,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
{"_aws":{"Timestamp":1796472000691,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='257322703124000'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"answer:442","message":"Conflict error: The projects route POST /projects/<project_id>/prototypes/<document_id>/pins/<pin_id>/replies is not available inside a workspace yet: it comes with a later release.","timestamp":"2026-12-05 12:00:00,694+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='257322703124000'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='257322699423824'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='257322699424160'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='257322699424496'>","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
{"level":"INFO","location":"lambda_handler:6097","message":"Returning response","timestamp":"2026-12-05 12:00:00,694+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='257322703124000'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='257322699423824'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='257322699424160'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='257322699424496'>","status_code":409,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,694+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='257322703124000'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='257322699424160'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='257322699424496'>","cpu_ms":3.0,"wall_ms":3.0,"cpu_pct_of_allocation":690.5,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:api.py:442 Conflict error: The projects route POST /projects/<project_id>/prototypes/<document_id>/pins/<pin_id>/replies is not available inside a workspace yet: it comes with a later release.
INFO     test-voc-api:projects_handler.py:6097 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:api.py:442 Conflict error: The projects route POST /projects/<project_id>/prototypes/<document_id>/pins/<pin_id>/replies is not available inside a workspace yet: it comes with a later release.
INFO     test-voc-api:projects_handler.py:6097 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_prototype_pins_workspace.py::test_another_workspaces_member_gets_a_missing_projects_404_for_a_pin[reply]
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

voc-datalake/lambda/api/test/test_prototype_pins_workspace.py .          [100%]

============================== 1 passed in 0.79s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_prototype_pins_workspace.py .          [100%]

============================== 1 passed in 0.79s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_prototype_pins_workspace.py .          [100%]

============================== 1 passed in 0.76s ===============================
```

## Reasons

- **Tests the item.** Another workspaces member gets a missing projects 404 for a pin.
- **Real path.** The real projects handler (`lambda_handler` through the suite's world, the seam on) with the real pin, prototype and document stores over the suite's moto tables and bucket; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, rows, keys and texts are the test's literals and the suite's seed, not values computed by the code under test.
- **Fails on the break.** With the break (a pin's reply route is left out of the threaded pin routes (so in a workspace it answers the not-yet 409)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/224 on voc-lead's carry of voc-mp-g's 3h-S7 slices as 7.297.00 (tree 7074298d, at dd26f0997), the first record of this test: the Break, Red and Green above are this run's.
- **Judged** by voc-eval/225 on voc-lead's carry of voc-mp-g's 3h-S7 slices as 7.297.00 (tree 65319a22, at dd26f0997), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 3ae5d0e2 at bd21202f1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/231 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 3a35cad73): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
