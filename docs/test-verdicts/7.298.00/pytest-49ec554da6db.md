---
item: 7.298.00
test: voc-datalake/lambda/api/test/test_prototype_routes_workspace.py::test_a_saved_versions_feedback_reads_each_versions_own_form
digest: 947ec8a91f9ec5b4412ad50e679856773fdd37f02c523016c088b2e9f573d00c
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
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

A prototype's outline and walkthrough take their workspace, and the prototype store keeps its own (3h-S7, part 2a): in a workspace a version's row, its object under `ws/{ws}/` and its pin form (under the workspace's own form id, stored on the row) are the workspace's; a save is the next version there; a saved version's pins and feedback are read from its own form; with the switch off a save is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_prototype_routes_workspace.py::test_a_saved_versions_feedback_reads_each_versions_own_form
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at dd26f0997, the carry's HEAD (it descends from each item's parent).

## Break

The feedback lists each version's pins from the deployment's pin partition.

```diff
diff --git a/voc-datalake/lambda/shared/prototype_feedback.py b/voc-datalake/lambda/shared/prototype_feedback.py
index 9523f2ebe..a7dcc3a98 100644
--- a/voc-datalake/lambda/shared/prototype_feedback.py
+++ b/voc-datalake/lambda/shared/prototype_feedback.py
@@ -235,7 +235,7 @@ def _pins_of(pins_table: Any, read: list[dict[str, Any]], forms: Mapping[str, st
     cut: list[dict] = []
     for entry in read:
         form_id = forms[entry['document_id']]
-        listed = prototype_pins.list_pins(pins_table, form_id, status, workspace=workspace)
+        listed = prototype_pins.list_pins(pins_table, form_id, status, workspace=None)
         if len(listed) >= prototype_pins.MAX_PINS_LISTED:
             cut.append({**entry, 'reason': CUT_REASON_PIN_CAP})
         pins += [{**pin, **entry, 'form_id': form_id} for pin in listed]
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_________ test_a_saved_versions_feedback_reads_each_versions_own_form __________
voc-datalake/lambda/api/test/test_prototype_routes_workspace.py:309: in test_a_saved_versions_feedback_reads_each_versions_own_form
    assert texts == ['own form']
E   AssertionError: assert [] == ['own form']
E     
E     Right contains one more item: 'own form'
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-06 12:00:00,780+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='267024058722896'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='267024058723232'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='267024058723568'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='267024058723904'>","status_code":201,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,781+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='267024058722896'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='267024058723568'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='267024058723904'>","cpu_ms":35.0,"wall_ms":35.0,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796558400781,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='267024058722896'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-06 12:00:00,799+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='267024058722896'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='267024058723232'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='267024058723568'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='267024058723904'>","status_code":200,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-06 12:00:00,799+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='267024058722896'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='267024058723568'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='267024058723904'>","cpu_ms":15.9,"wall_ms":15.9,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_prototype_routes_workspace.py::test_a_saved_versions_feedback_reads_each_versions_own_form
============================== 1 failed in 0.90s ===============================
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

voc-datalake/lambda/api/test/test_prototype_routes_workspace.py .        [100%]

============================== 1 passed in 0.94s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_prototype_routes_workspace.py .        [100%]

============================== 1 passed in 0.86s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_prototype_routes_workspace.py .        [100%]

============================== 1 passed in 0.87s ===============================
```

## Reasons

- **Tests the item.** A saved versions feedback reads each versions own form.
- **Real path.** The real projects handler (`lambda_handler` through the suite's world, the seam on) with the real pin, prototype and document stores over the suite's moto tables and bucket; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, rows, keys and texts are the test's literals and the suite's seed, not values computed by the code under test.
- **Fails on the break.** With the break (the feedback lists each version's pins from the deployment's pin partition), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/224 on voc-lead's carry of voc-mp-g's 3h-S7 slices as 7.298.00 (tree 7074298d, at dd26f0997), the first record of this test: the Break, Red and Green above are this run's.
- **Judged** by voc-eval/225 on voc-lead's carry of voc-mp-g's 3h-S7 slices as 7.298.00 (tree 65319a22, at dd26f0997), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 3ae5d0e2 at bd21202f1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/231 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 3a35cad73): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's edits; the recorded break's line was rewritten (the pins' form now `form_id`), so the same change (the pins listed in the deployment) was made on today's line The Break above is the recorded one, replayed; the Red and Green above are this run's.
