---
item: 7.514.00
test: voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_every_write_from_a_public_board_page_is_refused_until_f3_and_changes_nothing[own-request-edit]
digest: 47476c7622735414c2b858108b4ee969b82159d248dc6cef347122989da988e6
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: ecf475a6b9eed8a5a65f6e4417f2c42d4dfe362c
tree: 4bba21eed95d3a62f8bb4655ec2d07238d9102fa
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h, the feedback boards' workspace form, B3c-1 (voc-mp-g's B3 design, ~/reports/voc-mp-g-b3-design.md, Q1 and Q3 as recommended; on 7.513.00): the board routes' public way into a workspace.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_every_write_from_a_public_board_page_is_refused_until_f3_and_changes_nothing[own-request-edit]'
```

## Break

In `voc-datalake/lambda/shared/feature_boards_access.py`, `if event.get('httpMethod') != 'GET':  # every board read is a GET route` became `if False:  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/feature_boards_access.py b/voc-datalake/lambda/shared/feature_boards_access.py
--- a/voc-datalake/lambda/shared/feature_boards_access.py
+++ b/voc-datalake/lambda/shared/feature_boards_access.py
@@ -190,7 +190,7 @@
     workspace = board_page_workspace(event, FAILED_WORKSPACE)
     if workspace is None:
         raise NotFoundError(BOARD_NOT_FOUND)
-    if event.get('httpMethod') != 'GET':  # every board read is a GET route
+    if False:  # voc-eval3 break
         raise ValidationError(NOT_ON_PUBLIC_BOARD_YET, code=NOT_PER_WORKSPACE_YET_CODE)
     return scope_for(viewer, workspace, seeds=False,
                      workspace_slug=request_header(event, BOARD_WORKSPACE_HEADER) or '')
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_every_write_from_a_public_board_page_is_refused_until_f3_and_changes_nothing[own-request-edit] _
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py:173: in test_every_write_from_a_public_board_page_is_refused_until_f3_and_changes_nothing
    assert (status, answer['error']) == (400, NOT_ON_PUBLIC_BOARD_YET)
                    ^^^^^^^^^^^^^^^
E   KeyError: 'error'
----------------------------- Captured stdout call -----------------------------
{"level":"WARNING","location":"_unreadable:79","message":"Raw copy not written: the source policy is unreadable","timestamp":"2026-12-10 12:00:00,695+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278410125998272'>","function_memory_size":"<MagicMock name='mock.lambda_context.memory_limit_in_mb' id='278410125993232'>","function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278410125993568'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278410125994240'>","source":"feature_requests","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-10 12:00:00,695+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278410125998272'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='278410125993568'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='278410125994240'>","cpu_ms":22.6,"wall_ms":22.6,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796904000695,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='278410125998272'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
ERROR    test-voc-api:source_profiles.py:471 Source profiles lookup failed; using defaults
Traceback (most recent call last):
  File "<scratch>/voc-datalake/lambda/shared/source_profiles.py", line 469, in _cached_settings
    settings = load_source_settings(get_dynamodb_resource().Table(table_name), scope)
  File "<scratch>/voc-datalake/lambda/shared/source_profiles.py", line 386, in load_source_settings
    item = get_config_item(table, SOURCES_KIND, SOURCES_SETTINGS_KEY, scope)
  File "<scratch>/voc-datalake/lambda/shared/workspace_config.py", line 38, in get_config_item
    return get_scoped_item(table, config_key(kind, deployment_key, scope), scope, **options)
  File "<scratch>/voc-datalake/lambda/shared/workspace_config.py", line 49, in get_scoped_item
    response = ws_table(scope, table).get_item(key, **options)
  File "<scratch>/voc-datalake/lambda/shared/ws_repo.py", line 1682, in get_item
    return self._unscoped_table.get_item(Key=dict(key), **kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^
    response = action(self, *args, **kwargs)
    response = getattr(parent.meta.client, operation_name)(*args, **params)
    return self._make_api_call(operation_name, kwargs)
           ~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^
  File "<scratch>/voc-datalake/lambda/shared/test/strict_iam.py", line 128, in judged_call
    return original(self, operation_name, api_params)
    return func(*args, **kwargs)
    raise error_class(parsed_response, operation_name)
botocore.errorfactory.ResourceNotFoundException: An error occurred (ResourceNotFoundException) when calling the GetItem operation: Requested resource not found
WARNING  test-voc-api:raw_copy.py:79 Raw copy not written: the source policy is unreadable
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_every_write_from_a_public_board_page_is_refused_until_f3_and_changes_nothing[own-request-edit]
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

voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]

============================== 1 passed in 0.77s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]

============================== 1 passed in 0.78s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]

============================== 1 passed in 0.79s ===============================
```

## Reasons

Reads only: the reporter's own edits too, which the deployment's boards allow her; A's request unchanged. This case: `own-request-edit`. Real path: the engagement API through its handler (the boards' routes, shared/feature_boards_access.py and shared/workspace_routing.py's slug guard) over moto's tables with the cross-workspace suite's two seeded workspaces; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (7 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged by another evaluator on the helper's own patch; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
