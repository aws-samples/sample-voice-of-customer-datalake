---
item: 7.471.00
test: voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_it_is_turned_on_there_the_heartbeat_waking_it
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

3g3-r2b: the agents' heartbeat wakes default's agents in default's workspace (on 7.470.00, r2a).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_it_is_turned_on_there_the_heartbeat_waking_it
```

## Break

Enable of an agent in a workspace, the engineering scope's too, answers 200 but writes it off ('enabled': enabled and context is None): no agent of a workspace is ever turned on there.

```diff
diff --git a/voc-datalake/lambda/api/agents_handler.py b/voc-datalake/lambda/api/agents_handler.py
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -706,7 +706,7 @@
     agent = _stored_agent(agent_id, context=context)
     if enabled:
         _refuse_engineering_in_workspace(agent, context)
-    change: dict[str, Any] = {'enabled': enabled, **(_owner_when_turned_on(agent, caller) if enabled else {})}
+    change: dict[str, Any] = {'enabled': enabled and context is None, **(_owner_when_turned_on(agent, caller) if enabled else {})}  # voc-eval break
     if enabled and agent.get('enabled') is not True and not store.is_engineering_agent(agent):
         # (3g3-r2d) in the run scope's workspace an owner who left is refused (409 OWNER_LEFT), as at a run's start,
         # never kept: an agent with no owner takes its enabler (7.462.00), any other has its owner chosen again. Only
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_workspace.py F                  [100%]
voc-datalake/lambda/api/test/test_agents_workspace.py:259: in test_it_is_turned_on_there_the_heartbeat_waking_it
E   assert (200, False) == (200, True)
E     
E     At index 1 diff: False != True
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_it_is_turned_on_there_the_heartbeat_waking_it
========================= 1 failed, 1 warning in 0.92s =========================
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
========================= 1 passed, 1 warning in 0.73s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_workspace.py .                  [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

## Reasons

3g3-r2b: the heartbeat wakes default's agents in default's workspace, so an agent there may be turned on. Real path: the agents' heartbeat's own tick (agents/heartbeat/handler.py) over moto's tables, the membership read a stand-in where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (10 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 58 (at ad1817090 with its staged landing fix, tree 87e705c5), for its own evaluator, voc-eval3: train 58 (7.582.00 to 7.591.00) moved the lines the earlier Break changed. The Break here is the same bug on the current lines; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
