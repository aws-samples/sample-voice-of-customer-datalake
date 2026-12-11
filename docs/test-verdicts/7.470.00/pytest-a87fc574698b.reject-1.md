---
item: 7.470.00
test: voc-datalake/lambda/shared/test/test_agents_store_workspace_runs.py::TestARunInAWorkspace::test_its_start_writes_the_workspaces_keys_its_listing_and_its_registry_row
digest: 538050d6b3d21e863d388b6c8b6015d2ff32d8f16d53ed2b0453fa3e11c04702
verdict: REJECT
evaluator: voc-eval3/1
author: voc-mp-l/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: false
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

The recorded break replayed on this tree. The test is red by a crash, NOT at its own assertion:

```
_ TestARunInAWorkspace.test_its_start_writes_the_workspaces_keys_its_listing_and_its_registry_row _
voc-datalake/lambda/shared/test/test_agents_store_workspace_runs.py:51: in test_its_start_writes_the_workspaces_keys_its_listing_and_its_registry_row
    assert rows[f'WS#{WS}#AGENT_REGISTRY', f"RUN#{run['run_id']}"]['run_id'] == run['run_id']
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   KeyError: ('WS#ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA#AGENT_REGISTRY', 'RUN#ar_01a2506006006a5713c5')
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_agents_store_workspace_runs.py::TestARunInAWorkspace::test_its_start_writes_the_workspaces_keys_its_listing_and_its_registry_row
============================== 1 failed in 0.56s ===============================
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

voc-datalake/lambda/shared/test/test_agents_store_workspace_runs.py .    [100%]

============================== 1 passed in 0.54s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_agents_store_workspace_runs.py .    [100%]

============================== 1 passed in 0.53s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_agents_store_workspace_runs.py .    [100%]

============================== 1 passed in 0.53s ===============================
```

## Reasons

`test_its_start_writes_the_workspaces_keys_its_listing_and_its_registry_row`: as its name says. Real path: the agents' run store, the Agents API through its handler, the conductor's and the runtime's scope gates, over moto's tables (Step Functions a stand-in); nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.

## Why REJECT (train 47 (A), voc-eval3/1, at 688a5a0a4)

- **fails_on_break (false): no break of the rule is red at the test's own assertion.** The Red above is the recorded Break's replay, a crash (`KeyError: ('WS#ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA#AGENT_REGISTRY', 'RUN#ar_01a2506006006a5713c5')`), which my re-record of 07:3x wrongly took as red (voc-lead 07:46). The hard delete reads only the registry row's key (jobs/workspace_delete/sweeps.py _agent_partitions parses its sk), so every break of 'the run's journal registered in the workspace's registry' leaves no row at (WS#{ws}#AGENT_REGISTRY, RUN#{run}) and the test's rows[...] lookup raises KeyError before its comparison; a row at that key with a wrong run_id attribute still registers the journal for the delete (not this rule).
- **The test-shape fix (for the item's author; the behaviour is unchanged):** assert rows.get((f'WS#{WS}#AGENT_REGISTRY', f"RUN#{run['run_id']}"), {}).get('run_id') == run['run_id']
