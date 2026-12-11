---
item: 7.456.00
test: voc-datalake/lambda/memory/test/test_extractor_category_workspace.py::test_the_workspaces_own_restriction_restricts_its_session
digest: dd5f33133e74d0fafe672106d91693236309232094ce4d94bef9af6ffa5a2904
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-k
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

A person's category access is each workspace's own.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/memory/test/test_extractor_category_workspace.py::test_the_workspaces_own_restriction_restricts_its_session
```

## Break

In `voc-datalake/lambda/memory/extractor/handler.py`, `row = aggregates.get_item(Key=access_key(owner_sub, workspace=workspace)).get('Item')` became `row = aggregates.get_item(Key=access_key(owner_sub, workspace=None)).get('Item')  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/memory/extractor/handler.py b/voc-datalake/lambda/memory/extractor/handler.py
index f080bb458..149600011 100644
--- a/voc-datalake/lambda/memory/extractor/handler.py
+++ b/voc-datalake/lambda/memory/extractor/handler.py
@@ -288,7 +288,7 @@ def is_restricted(owner_sub: str, *, workspace: WorkspaceScope | None) -> bool:
     if aggregates is None:
         return True
     try:
-        row = aggregates.get_item(Key=access_key(owner_sub, workspace=workspace)).get('Item')
+        row = aggregates.get_item(Key=access_key(owner_sub, workspace=None)).get('Item')  # voc-eval3 break
     except Exception:  # noqa: BLE001 - see fail-safe above
         logger.warning('Category access read failed; treating the source as restricted')
         return True
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
__________ test_the_workspaces_own_restriction_restricts_its_session ___________
voc-datalake/lambda/memory/test/test_extractor_category_workspace.py:64: in test_the_workspaces_own_restriction_restricts_its_session
    assert _restricted_in_a(world, monkeypatch, worker_context) is True
E   AssertionError: assert False is True
E    +  where False = _restricted_in_a(MemoryWorld(memory=dynamodb.Table(name='test-memory'), aggregates=dynamodb.Table(name='test-aggregates'), conversation...23456789012/test-memory-queue', converse=<MagicMock id='259653175926064'>, classifier=<MagicMock id='259653175927072'>), <_pytest.monkeypatch.MonkeyPatch object at 0xec273a7b9cd0>, <MagicMock id='259653175925392'>)
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,274+0000","service":"test-voc","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='259653175931776'>","function_memory_size":512,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='259653175932448'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='259653175932784'>","cpu_ms":22.3,"wall_ms":22.3,"cpu_pct_of_allocation":345.5,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws":{"Timestamp":1796990400274,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='259653175931776'>","service":"test-voc","ColdStart":[1.0]}
{"_aws":{"Timestamp":1796990400274,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["service"]],"Metrics":[{"Name":"MemoriesCreated","Unit":"Count"}]}]},"service":"test-voc","MemoriesCreated":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/memory/test/test_extractor_category_workspace.py::test_the_workspaces_own_restriction_restricts_its_session
============================== 1 failed in 0.36s ===============================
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

voc-datalake/lambda/memory/test/test_extractor_category_workspace.py .   [100%]

============================== 1 passed in 0.34s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/memory/test/test_extractor_category_workspace.py .   [100%]

============================== 1 passed in 0.33s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/memory/test/test_extractor_category_workspace.py .   [100%]

============================== 1 passed in 0.34s ===============================
```

## Reasons

`test_the_workspaces_own_restriction_restricts_its_session`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
