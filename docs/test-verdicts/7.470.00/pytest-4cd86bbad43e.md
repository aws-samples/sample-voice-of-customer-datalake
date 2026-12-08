---
item: 7.470.00
test: voc-datalake/lambda/agents/test/test_store_workspace_runs.py::test_a_cancelled_workspace_runs_end_leaves_its_listing
digest: 6ac4158b483d0f1a6ee2049c09f3b762c9a9391e13cb73808aa5fd8617a9b396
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/test/test_store_workspace_runs.py::test_a_cancelled_workspace_runs_end_leaves_its_listing
```

## Break

In `voc-datalake/lambda/agents/store.py`, `'UpdateExpression': 'SET finished_at = if_not_exists(finished_at, :now) REMOVE gsi1pk, gsi1sk',` became `'UpdateExpression': 'SET event_seq = if_not_exists(event_seq, :now) REMOVE gsi1pk, gsi1sk',  # voc-eval3 break`. In my scratch tree at train 29's frozen sha (e1b8b3850, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/agents/store.py b/voc-datalake/lambda/agents/store.py
index 98ab6c027..539c2b26e 100644
--- a/voc-datalake/lambda/agents/store.py
+++ b/voc-datalake/lambda/agents/store.py
@@ -279,7 +279,7 @@ def finish_run(agent_id: str, run_id: str, status: str, error: str | None = None
 def mark_cancelled_finished(agent_id: str, run_id: str) -> None:
     """A cancelled run: stamp finished_at and leave the active index (status untouched)."""
     request = {'Key': _run_key(agent_id, run_id),
-               'UpdateExpression': 'SET finished_at = if_not_exists(finished_at, :now) REMOVE gsi1pk, gsi1sk',
+               'UpdateExpression': 'SET event_seq = if_not_exists(event_seq, :now) REMOVE gsi1pk, gsi1sk',  # voc-eval3 break
                'ConditionExpression': '#status = :cancelled', 'ExpressionAttributeNames': {'#status': 'status'},
                'ExpressionAttributeValues': {':now': now_iso(), ':cancelled': RUN_CANCELLED}}
     try:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
____________ test_a_cancelled_workspace_runs_end_leaves_its_listing ____________
voc-datalake/lambda/agents/test/test_store_workspace_runs.py:66: in test_a_cancelled_workspace_runs_end_leaves_its_listing
    assert ('finished_at' in run, 'gsi1pk' in run) == (True, False)
E   assert (False, False) == (True, False)
E     
E     At index 0 diff: False != True
E     Use -v to get more diff

FAILED voc-datalake/lambda/agents/test/test_store_workspace_runs.py::test_a_cancelled_workspace_runs_end_leaves_its_listing
========================= 1 failed, 3 passed in 0.71s ==========================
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

voc-datalake/lambda/agents/test/test_store_workspace_runs.py .           [100%]

============================== 1 passed in 0.27s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/agents/test/test_store_workspace_runs.py .           [100%]

============================== 1 passed in 0.27s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/agents/test/test_store_workspace_runs.py .           [100%]

============================== 1 passed in 0.28s ===============================
```

## Reasons

`test_a_cancelled_workspace_runs_end_leaves_its_listing`: as its name says. Real path: the agents' run store, the Agents API through its handler, the conductor's and the runtime's scope gates, over moto's tables (Step Functions a stand-in); nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
