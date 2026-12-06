---
item: 7.299.00
test: voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_prototypes_delete_in_a_workspace_removes_its_row_and_its_own_object_only
digest: 61a6dad63c04e69aff64aa3b81f997d1d281aa4f073b02dfe78c0085de28e145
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

A prototype's delete in a workspace (3h-S7, part 2b): its row and its own `ws/{ws}/` object go, recorded as the workspace's; its other prototypes, and the deployment's row and object of the same ids, stay.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_prototypes_delete_in_a_workspace_removes_its_row_and_its_own_object_only
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at dd26f0997, the carry's HEAD (it descends from each item's parent).

## Break

A prototype's delete removes the deployment's object of the same ids, not the workspace's own.

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -3612,7 +3612,7 @@
     """What follows a committed document delete: its prototype HTML (``workspace``'s object), the record (naming
     ``workspace``), the citing documents (``workspace``'s)."""
     if sort_key.startswith('PROTOTYPE#'):
-        _delete_prototype_html(project_id, document_id, workspace=workspace)
+        _delete_prototype_html(project_id, document_id, workspace=None)
     target = delete_target(workspace, project_id=project_id, document_id=document_id)
     record_delete(projects_table, kind='document', target=target, actor=actor)
     if revisions:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_prototypes_delete_in_a_workspace_removes_its_row_and_its_own_object_only _
voc-datalake/lambda/api/test/test_deletes_workspace.py:209: in test_a_prototypes_delete_in_a_workspace_removes_its_row_and_its_own_object_only
    assert f'ws/{WS_A}/prototypes/{P_A}/pr1.html' not in keys
E   AssertionError: assert 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/prototypes/proj_20261127090000_aaaa0000/pr1.html' not in ['avatars/pe1/a.png', 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/avatars/pe1/a.png', 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/prototyp...W9X2Y4A5B6C7D8/prototypes/proj_20261127090000_aaaa0000/pr1.html', 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/avatars/pe1/a.png']
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"lambda_handler:6097","message":"Returning response","timestamp":"2026-12-05 12:00:00,904+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='277909142000304'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='277909142000640'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='277909142000976'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='277909142001312'>","status_code":200,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-05 12:00:00,905+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='277909142000304'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='277909142000976'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='277909142001312'>","cpu_ms":73.4,"wall_ms":73.4,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796472000905,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='277909142000304'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:projects_handler.py:6097 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_deletes_workspace.py::test_a_prototypes_delete_in_a_workspace_removes_its_row_and_its_own_object_only
============================== 1 failed in 1.02s ===============================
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

voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]

============================== 1 passed in 1.01s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]

============================== 1 passed in 1.04s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_deletes_workspace.py .                 [100%]

============================== 1 passed in 1.11s ===============================
```

## Reasons

- **Tests the item.** A prototypes delete in a workspace removes its row and its own object only.
- **Real path.** The real projects handler (`lambda_handler` through the suite's world, the seam on) with the real pin, prototype and document stores over the suite's moto tables and bucket; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, rows, keys and texts are the test's literals and the suite's seed, not values computed by the code under test.
- **Fails on the break.** With the break (a prototype's delete removes the deployment's object of the same ids, not the workspace's own), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/224 on voc-lead's carry of voc-mp-g's 3h-S7 slices as 7.299.00 (tree 7074298d, at dd26f0997), the first record of this test: the Break, Red and Green above are this run's.
- **Judged** by voc-eval/225 on voc-lead's carry of voc-mp-g's 3h-S7 slices as 7.299.00 (tree 65319a22, at dd26f0997), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 3ae5d0e2 at bd21202f1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: on the train at 3a35cad73: 7.324.00 (3h-S4 part 2, a project's delete in a workspace) and its landing fixes changed this test's file or a test module it imports, so its digest moved; its assertions are unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
