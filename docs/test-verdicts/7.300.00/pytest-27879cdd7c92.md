---
item: 7.300.00
test: voc-datalake/lambda/api/test/test_company_context_workspace.py::test_objectives_saved_in_a_workspace_tick_its_onboarding_step
digest: 89782daa958daf45f1dfba4594b12c5a6fa54a53cdfcd106e5c54c3f7a6f8b46
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-i/author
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

Company context per workspace, part 1: the company context (vision and objectives), a person's own objectives
and the design system's rows (`config` and `REF#{id}`) become a workspace's, behind the projects seam.
- The six routes of `CONTEXT_ROUTES` (GET and PUT of `/settings/company-context`, `/settings/my-context` and
  `/settings/design-system`) take their scope from the projects seam (`project_scope`). While its `RESOLVE` is off,
  as in production until the flip, every request is the deployment's, exactly as before.
- With the seam on, a request naming a workspace reads and writes that workspace's rows only: its members read, its
  admins write (the deployment's `admins` group grants nothing inside it), and a person's objectives are their own
  there. A workspace the caller may not enter is the one 404, before any read, changing nothing.
- The design system's object routes (`DESIGN_OBJECT_ROUTES`: the logo upload, the references and their refresh,
  archive, apply and logo, the design-tool tokens) are refused by name inside a workspace until part 2.
- Onboarding's "Set your objectives" step reads the row the my-context route writes.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_company_context_workspace.py::test_objectives_saved_in_a_workspace_tick_its_onboarding_step
```

Every run below is this command, run from the root of a scratch tree checked out at 9a3fe8413 (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

Onboarding's objectives step keeps reading the person's deployment row with the seam on.

```diff
diff --git a/voc-datalake/lambda/shared/onboarding.py b/voc-datalake/lambda/shared/onboarding.py
--- a/voc-datalake/lambda/shared/onboarding.py
+++ b/voc-datalake/lambda/shared/onboarding.py
@@ -260,7 +260,7 @@
         # (api/settings_handler.py ``CONTEXT_ROUTES``: a person's objectives flip with projects), their deployment row
         # until then, in a workspace too, as before. (A platform admin who entered a workspace without being a member
         # gets its scope here but the one 404 on that route, so the step never ticks for them there.)
-        objectives_scope = scope if project_request_scope.RESOLVE else None
+        objectives_scope = None
         return bool(get_my_context(table, sub, workspace=objectives_scope)['objectives'])
     return _has_a_row(table, scope, test_responses_partition(scope))
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
________ test_objectives_saved_in_a_workspace_tick_its_onboarding_step _________
voc-datalake/lambda/api/test/test_company_context_workspace.py:411: in test_objectives_saved_in_a_workspace_tick_its_onboarding_step
    assert _objectives_ticked(world) is True
E   AssertionError: assert False is True
E    +  where False = _objectives_ticked(World(call=<function _caller.<locals>.call at 0xe1a1b3b917a0>, doubles={'cognito': <MagicMock id='248084653470592'>, '...ync' id='248084624183312'>, 'assist': <MagicMock name='invoke_lambda_async' id='248084624184320'>}, deployment_mark=''))
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,670+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='248084624186336'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='248084624187008'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='248084624187344'>","cpu_ms":8.3,"wall_ms":8.3,"cpu_pct_of_allocation":691.0,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796990400670,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='248084624186336'>","service":"test-voc-api","ColdStart":[1.0]}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,680+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='248084624186336'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='248084624187008'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='248084624187344'>","cpu_ms":9.4,"wall_ms":9.4,"cpu_pct_of_allocation":690.9,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,684+0000","service":"test-voc-api","cold_start":false,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='248084624186336'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='248084624187008'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='248084624187344'>","cpu_ms":4.1,"wall_ms":4.1,"cpu_pct_of_allocation":690.8,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_company_context_workspace.py::test_objectives_saved_in_a_workspace_tick_its_onboarding_step
============================== 1 failed in 0.78s ===============================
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

voc-datalake/lambda/api/test/test_company_context_workspace.py .         [100%]

============================== 1 passed in 0.77s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_company_context_workspace.py .         [100%]

============================== 1 passed in 0.79s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_company_context_workspace.py .         [100%]

============================== 1 passed in 0.77s ===============================
```

## Reasons

- **tests_item**: objectives a member saves in workspace A tick A's "Set your objectives" onboarding step.
- **real_path**: the settings Lambda's own routes run through its Powertools app (`world.call`, the cross-workspace suite's `settings_world`) over moto's DynamoDB tables (the aggregates table and the workspaces table with A's and B's members), with the handler's own scope, gates, stores (`shared/company_context.py`, `shared/onboarding.py`) and the projects seam's resolver. The seam's `RESOLVE` is set on by the test, as the flip will set it; the faked parts are the edges only: the deployment's design-tool secret and logo reads, which fail the test if reached.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected visions, guidelines, ids, statuses and rows are the test's literals (each value
  names its scope) or rows read back from the tables, not values the handler computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree f9877e61 at c92ac348a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/242 on voc-lead's train 13 (at 93eddc019) as 7.300.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 28 (at f8fa1920e) as 7.300.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e) with voc-lead's landing fixes staged (tree ef03e128), taken for voc-eval (the Mac's 04:22): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
