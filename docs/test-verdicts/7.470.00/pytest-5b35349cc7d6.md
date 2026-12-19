---
item: 7.470.00
test: voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_a_second_run_now_there_is_refused_as_busy_read_in_its_own_keys
digest: 598e538a7f504f19944c936ca2a3ec92d51f91483642e4b2d1f3b71233b045cb
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-l/author
sha: 243444ff4
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_a_second_run_now_there_is_refused_as_busy_read_in_its_own_keys
```

## Break

In `voc-datalake/lambda/api/agents_handler.py`, `raise _run_refused(agent_id, RUN_IN_PROGRESS, context=context)` became `raise _run_refused(agent_id, RUN_IN_PROGRESS)  # voc-eval3 break`. In my scratch tree at train 29's frozen sha (e1b8b3850, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/agents_handler.py b/voc-datalake/lambda/api/agents_handler.py
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -789,7 +789,7 @@
         workflow_revision=store.plain(workflow.get('revision')) or 1, workspace=_scope(context),
     ), now=now)
     if run is None:
-        raise _run_refused(agent_id, RUN_IN_PROGRESS, context=context)
+        raise _run_refused(agent_id, RUN_IN_PROGRESS)  # voc-eval3 break
     run = store.launch_run(table, run, now=now)
     logger.info('Agent run started', extra={'agent_id': agent_id, 'run_id': run['run_id'], 'trigger': 'manual'})
     return _json(202, {'run': store.run_view(run)})
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_workspace.py F                  [100%]
voc-datalake/lambda/api/test/test_agents_workspace.py:267: in test_a_second_run_now_there_is_refused_as_busy_read_in_its_own_keys
E   AssertionError: assert (202, 404, 'Agent not found') == (202, 409, 'T... in progress')
E     
E     At index 1 diff: 404 != 409
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_a_second_run_now_there_is_refused_as_busy_read_in_its_own_keys
========================= 1 failed, 1 warning in 0.82s =========================
```

## Green

After `agents_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_workspace.py .                  [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_workspace.py .                  [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_workspace.py .                  [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

## Reasons

The run lock's refusal reads the agent again (7.462.00 ``_run_refused``) in the run's workspace: the busy 409, never the 404 of the deployment's rows, where the agent is not. Real path: the agents' run store, the Agents API through its handler, the conductor's and the runtime's scope gates, over moto's tables (Step Functions a stand-in); nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 58 (at ad1817090 with its staged landing fix, tree 87e705c5), for its own evaluator, voc-eval3: train 58 (7.582.00 to 7.591.00) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
