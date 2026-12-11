---
item: 7.148.00
test: voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_revoked_link_of_the_project_is_deleted_too
digest: 14f3d130232e9b7f99328edc69e8484eaee87e4b09883f38cb05095e2b067673
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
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

A privacy fix (P1, from a live check): a project's delete takes its review links with it (each recorded first, naming the project and a digest of the link, never the link's id), a reviewer's reply checks that the shared document still exists, and a link's create is refused once the project's delete has begun.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_revoked_link_of_the_project_is_deleted_too
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cccce378b, the carry's base.

## Break

The project's delete no longer sweeps its review links (`_delete_project_review_links` not called).

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
index 9b6802930..f1376ab03 100644
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -1733,7 +1733,7 @@ def delete_project(project_id: str, *, workspace: WorkspaceScope | None,
     # The review links before any other sweep: a link outliving its project would still take a reviewer's reply into
     # the deleted series. Each link's audit row first, then its rows; then the series' comment threads (7.200.00),
     # before the documents that name a series go with the partition below.
-    _delete_project_review_links(project_id, project_key, actor, workspace=workspace)
+
 
     # Keep tombstoned META forever. Guarded writers either committed before the
     # fence (and are visible to these strongly consistent scans) or fail after
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
______________ test_a_revoked_link_of_the_project_is_deleted_too _______________
voc-datalake/lambda/api/test/test_project_delete_review_links.py:115: in test_a_revoked_link_of_the_project_is_deleted_too
    assert table.get_item(Key=review_link_key(share['share_id'], workspace=None),
E   AssertionError: assert {'pk': 'DOCSHARE#shr_74eb1bce6379051ef711770c65f9e210', 'sk': 'META', 'share_id': 'shr_74eb1bce6379051ef711770c65f9e210', 'project_id': 'p1', ...} is None
E    +  where {'pk': 'DOCSHARE#shr_74eb1bce6379051ef711770c65f9e210', 'sk': 'META', 'share_id': 'shr_74eb1bce6379051ef711770c65f9e210', 'project_id': 'p1', ...} = <built-in method get of dict object at 0xf989c54f66c0>('Item')
E    +    where <built-in method get of dict object at 0xf989c54f66c0> = {'Item': {'pk': 'DOCSHARE#shr_74eb1bce6379051ef711770c65f9e210', 'sk': 'META', 'share_id': 'shr_74eb1bce6379051ef71177...i, 11 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}}.get
E    +      where {'Item': {'pk': 'DOCSHARE#shr_74eb1bce6379051ef711770c65f9e210', 'sk': 'META', 'share_id': 'shr_74eb1bce6379051ef71177...i, 11 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}} = get_item(Key={'pk': 'DOCSHARE#shr_74eb1bce6379051ef711770c65f9e210', 'sk': 'META'}, ConsistentRead=True)
E    +        where get_item = dynamodb.Table(name='projects').get_item
E    +        and   {'pk': 'DOCSHARE#shr_74eb1bce6379051ef711770c65f9e210', 'sk': 'META'} = review_link_key('shr_74eb1bce6379051ef711770c65f9e210', workspace=None)
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-11 12:00:00,693+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='274370018147504'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='274370018147840'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='274370018263120'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='274370018263456'>","status_code":200,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,694+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='274370018147504'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='274370018263120'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='274370018263456'>","cpu_ms":15.5,"wall_ms":15.5,"cpu_pct_of_allocation":691.0,"workspace_id":"UNATTRIBUTED"}
{"_aws":{"Timestamp":1796990400694,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='274370018147504'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-11 12:00:00,706+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='274370018147504'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='274370018147840'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='274370018263120'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='274370018263456'>","status_code":200,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,706+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='274370018147504'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='274370018263120'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='274370018263456'>","cpu_ms":11.5,"wall_ms":11.5,"cpu_pct_of_allocation":691.0,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"lambda_handler:6104","message":"Returning response","timestamp":"2026-12-11 12:00:00,714+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='274370018147504'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='274370018147840'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='274370018263120'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='274370018263456'>","status_code":200,"workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,715+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='274370018147504'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='274370018263120'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='274370018263456'>","cpu_ms":8.6,"wall_ms":8.6,"cpu_pct_of_allocation":690.9,"workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:projects_handler.py:6104 Returning response
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_revoked_link_of_the_project_is_deleted_too
============================== 1 failed in 0.83s ===============================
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

============================== 1 passed in 0.78s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_delete_review_links.py .       [100%]

============================== 1 passed in 0.73s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_delete_review_links.py .       [100%]

============================== 1 passed in 0.76s ===============================
```

## Reasons

- **Tests the item.** A revoked link of the project and its current one must both be gone after the delete, with no registry row.
- **Real path.** The projects API (`projects.delete_project`) and the reviewer routes run over the suite's moto table, the store edge; only the delete's S3 and voc-jobs sweeps are stubbed.
- **Not a tautology.** The expected statuses, answers and keys are literals of the test or rows read back from the table, not values the code under test computed.
- **Fails on the break.** With the delete no longer sweeping the links, the revoked link's row is still there (line 115).
- **Stable.** Green 3/3 after the restore (and its file, 17 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval2/1 on tree aa1cb7fd at e47b74861 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/102 on voc-lead's carry of 7.163.00 as 7.199.00 (tree cfad9b02, at 747e4d4af; this release moved the test's digest, or carried it): the same behaviour break; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval/103 on voc-lead's carry of 7.166.00 as 7.200.00 (tree bfe275fe, at cccce378b; this release moved the test's digest, or carried it): the same behaviour break; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: on the train at 3a35cad73: 7.324.00 (3h-S4 part 2, a project's delete in a workspace) and its landing fixes changed this test's file or a test module it imports, so its digest moved; its assertions are unchanged. Where the recorded break no longer applied as written (the code around it moved), the same change was made again on today's code, and the diff above is that one. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
