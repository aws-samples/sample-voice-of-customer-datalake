---
item: 7.470.00
test: voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_a_run_whose_owner_left_the_workspace_starts_nothing
digest: 23725fb0cc8ff3bf37e55b7b7bf3c3e6d3aa4e5f2a710aacb7e9c6ae63cdaeda
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-l/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_a_run_whose_owner_left_the_workspace_starts_nothing
```

## Break

(Refitted to the code as it is now, the same rule: a Run now whose owner left the workspace writes its run (the owner check moved after the start), so the 409 OWNER_LEFT comes only after the run's rows are written.) In `voc-datalake/lambda/api/agents_handler.py`, `if not isinstance(owner, str) or not owner or not is_current_member(context.ws, owner):` became `if False:  # voc-eval3 break`. In my scratch tree at train 29's frozen sha (e1b8b3850, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/agents_handler.py b/voc-datalake/lambda/api/agents_handler.py
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -795,7 +795,7 @@
     _refuse_ownerless_run(agent)
     if store.is_engineering_agent(agent):
         return _run_engineering_agent(table, agent, caller)
-    _start_checks(agent, context)
+    # voc-eval3 break: the owner check moved after the start
     workflow = _find_workflow(agent.get('workflow_id') or workflow_schema.DEFAULT_WORKFLOW_ID, context=context)
     if workflow is None:
         raise ConflictError("The agent's workflow no longer exists; choose another workflow")
@@ -806,6 +806,7 @@
     ), now=now)
     if run is None:
         raise _run_refused(agent_id, RUN_IN_PROGRESS, context=context)
+    _start_checks(agent, context)  # voc-eval3 break: an owner who left refused only after the run is written
     run = store.launch_run(table, run, now=now)
     logger.info('Agent run started', extra={'agent_id': agent_id, 'run_id': run['run_id'], 'trigger': 'manual'})
     return _json(202, {'run': store.run_view(run)})
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_workspace.py F                  [100%]
voc-datalake/lambda/api/test/test_agents_workspace.py:294: in test_a_run_whose_owner_left_the_workspace_starts_nothing
E   AssertionError: assert [{'pk': 'WS#w...6', ...}, ...] == [{'pk': 'WS#w...al('1'), ...}]
E     
E     At index 0 diff: {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#AGENT#ag_983e86bd7fc4', 'sk': 'META', 'gsi1pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#AGENTS', 'gsi1sk': 'Shipping crew', 'agent_id': 'ag_983e86bd7fc4', 'name': 'Shipping crew', 'description': 'Late parcels', 'enabled': False, 'owner_sub': 'sub-wendy', 'scope': {'all': False, 'categories': ['shipping'], 'subcategories': []}, 'instructions
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_a_run_whose_owner_left_the_workspace_starts_nothing
========================= 1 failed, 1 warning in 0.79s =========================
```

## Green

After `agents_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_workspace.py .                  [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_workspace.py .                  [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_workspace.py .                  [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_a_run_whose_owner_left_the_workspace_starts_nothing`: as its name says. Real path: the agents' run store, the Agents API through its handler, the conductor's and the runtime's scope gates, over moto's tables (Step Functions a stand-in); nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 58 (at ad1817090 with its staged landing fix, tree 87e705c5), for its own evaluator, voc-eval3: train 58 (7.582.00 to 7.591.00) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
