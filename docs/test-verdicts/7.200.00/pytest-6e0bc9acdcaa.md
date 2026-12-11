---
item: 7.200.00
test: voc-datalake/lambda/api/test/test_project_delete_threads.py::test_a_series_its_documents_name_goes_without_its_registry_row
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_delete_threads.py::test_a_series_its_documents_name_goes_without_its_registry_row
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cccce378b, the carry's base.

## Break

The documents' series are left out of the delete (the registry's only).

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -1528,7 +1528,7 @@
                            target=link.audit_target(project_id), actor=actor)
         document_share.delete_deployment_link(projects_table, project_id, link)
     delete_deployment_series(projects_table, project_id,
-                             series_ids | deployment_series_ids(projects_table, project_id), actor=actor)
+                             deployment_series_ids(projects_table, project_id), actor=actor)
 
 
 #: The reason a finished delete's audit row says it was written late (7.199.00): its ``deleted_at`` is the delete's
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
________ test_a_series_its_documents_name_goes_without_its_registry_row ________
voc-datalake/lambda/api/test/test_project_delete_threads.py:117: in test_a_series_its_documents_name_goes_without_its_registry_row
    assert _threads(table) == []
E   AssertionError: assert [{'pk': 'DCOM...': 'p1', ...}] == []
E     
E     Left contains 2 more items, first extra item: {'pk': 'DCOMMENTS#p1#ser_48ccef65df6cecf66ac635c6', 'sk': 'C#dc_000017969904007345929319aa', 'comment_id': 'dc_000017969904007345929319aa', 'project_id': 'p1', ...}
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-11 12:00:00,741+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263721988555840'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='263721988556848'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='263721988557184'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='263721988557520'>","status_code":200,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,742+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263721988555840'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='263721988557184'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='263721988557520'>","cpu_ms":17.0,"wall_ms":17.0,"cpu_pct_of_allocation":691.0,"workspace_id":"UNATTRIBUTED"}
{"_aws":{"Timestamp":1796990400742,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263721988555840'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-11 12:00:00,753+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263721988555840'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='263721988556848'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='263721988557184'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='263721988557520'>","status_code":200,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,753+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263721988555840'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='263721988557184'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='263721988557520'>","cpu_ms":10.5,"wall_ms":10.5,"cpu_pct_of_allocation":690.9,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-11 12:00:00,767+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263721988555840'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='263721988556848'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='263721988557184'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='263721988557520'>","status_code":200,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,767+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='263721988555840'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='263721988557184'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='263721988557520'>","cpu_ms":13.8,"wall_ms":13.8,"cpu_pct_of_allocation":690.9,"workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log setup ------------------------------
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_project_delete_threads.py::test_a_series_its_documents_name_goes_without_its_registry_row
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

voc-datalake/lambda/api/test/test_project_delete_threads.py .            [100%]

============================== 1 passed in 0.86s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_delete_threads.py .            [100%]

============================== 1 passed in 0.82s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_delete_threads.py .            [100%]

============================== 1 passed in 0.83s ===============================
```

## Reasons

- **Tests the item.** A series the project's documents name goes even without its registry row (made before 7.48.00).
- **Real path.** The real `delete_project` over the suite's moto projects table (its S3 and voc-jobs sweeps stubbed, proven elsewhere), with threads made through the real review routes, the store edge.
- **Not a tautology.** The expected rows, counts, records and lines are literals of the test, not values the code under test computed.
- **Fails on the break.** With the documents' series left out, its threads stay (line 116).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/103 on voc-lead's carry of 7.166.00 as 7.200.00 (tree bfe275fe, at cccce378b; this release moved the test's digest, or carried it): the same behaviour break; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: on the train at 3a35cad73: 7.324.00 (3h-S4 part 2, a project's delete in a workspace) and its landing fixes changed this test's file or a test module it imports, so its digest moved; its assertions are unchanged. Where the recorded break no longer applied as written (the code around it moved), the same change was made again on today's code, and the diff above is that one. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
