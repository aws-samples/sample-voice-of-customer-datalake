---
item: 7.470.00
test: voc-datalake/lambda/shared/test/test_agents_store_workspace_runs.py::TestARunInAWorkspace::test_its_start_writes_the_workspaces_keys_its_listing_and_its_registry_row
digest: 898f3d10a751fa0156b63d1335fda7ce1a3a089e06866623e89c04fc9a01d370
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
sha: e1b8b385074cb7dcba9d781425eedd348c981d4d
tree: 1ea02c5eaddf8745e4307efd1daf02a7ab97a2d1
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-r2a: a run of default's agent in default's workspace, started, cancelled and decided by a person (the Mac's 22:08: 3g3-r in the one-scope shape).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_agents_store_workspace_runs.py::TestARunInAWorkspace::test_its_start_writes_the_workspaces_keys_its_listing_and_its_registry_row
```

## Break

In `voc-datalake/lambda/shared/agents_store.py`, `if workspace is not None:` became `if False:  # voc-eval3 break`. In my scratch tree at train 29's frozen sha (e1b8b3850, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/agents_store.py b/voc-datalake/lambda/shared/agents_store.py
index 4acdb63e1..b3cd5a215 100644
--- a/voc-datalake/lambda/shared/agents_store.py
+++ b/voc-datalake/lambda/shared/agents_store.py
@@ -1373,7 +1373,7 @@ def start_run(table: Any, agent: Mapping[str, Any], request: RunStart, *, now: d
     ]
     if request.issue_claim is not None:
         items.append({'Put': {'Item': dict(request.issue_claim), 'ConditionExpression': 'attribute_not_exists(pk)'}})
-    if workspace is not None:
+    if False:  # voc-eval3 break
         # The run's journal in the workspace's registry (``RUN#{run}``), which its hard delete walks
         # (jobs/workspace_delete/sweeps.py ``_AGENT_REGISTRY_KINDS``); last, so the issue claim keeps its place.
         items.append(_registry_entry(f'RUN#{run_id}', 'run_id', run_id, stamp, workspace))
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ TestARunInAWorkspace.test_its_start_writes_the_workspaces_keys_its_listing_and_its_registry_row _
voc-datalake/lambda/shared/test/test_agents_store_workspace_runs.py:51: in test_its_start_writes_the_workspaces_keys_its_listing_and_its_registry_row
    assert rows[f'WS#{WS}#AGENT_REGISTRY', f"RUN#{run['run_id']}"]['run_id'] == run['run_id']
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   KeyError: ('WS#ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA#AGENT_REGISTRY', 'RUN#ar_01a250600600a153b24c')

FAILED voc-datalake/lambda/shared/test/test_agents_store_workspace_runs.py::TestARunInAWorkspace::test_its_start_writes_the_workspaces_keys_its_listing_and_its_registry_row
========================= 1 failed, 15 passed in 0.85s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_agents_store_workspace_runs.py .    [100%]

============================== 1 passed in 0.47s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_agents_store_workspace_runs.py .    [100%]

============================== 1 passed in 0.47s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_agents_store_workspace_runs.py .    [100%]

============================== 1 passed in 0.46s ===============================
```

## Reasons

`test_its_start_writes_the_workspaces_keys_its_listing_and_its_registry_row`: as its name says. Real path: the agents' run store, the Agents API through its handler, the conductor's and the runtime's scope gates, over moto's tables (Step Functions a stand-in); nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
