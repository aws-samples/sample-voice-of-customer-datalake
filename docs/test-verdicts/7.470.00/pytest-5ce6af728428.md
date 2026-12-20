---
item: 7.470.00
test: voc-datalake/lambda/agents/test/test_state_machine_run_scope.py::TestTheEngineeringScopesWorkspace::test_the_conductor_binds_the_runs_workspace_first
digest: 7a5a32f696f7f68b6a66792cf0fb9cc6e398f2c6cb8d48b0a18e7765c6a96e29
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-l/author
sha: eaeea185b
tree: 08b1f94e29f76ead8d0cd71dd8469cccf83bfb38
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/test/test_state_machine_run_scope.py::TestTheEngineeringScopesWorkspace::test_the_conductor_binds_the_runs_workspace_first
```

## Break

In `voc-datalake/lambda/agents/conductor/handler.py`, `store.bind_scope(run_scope(event_scope(event)))` became `run_scope(event_scope(event))  # voc-eval3 break: checked, not bound; store.bind_scope(None)`. In my scratch tree at train 29's frozen sha (e1b8b3850, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/agents/conductor/handler.py b/voc-datalake/lambda/agents/conductor/handler.py
--- a/voc-datalake/lambda/agents/conductor/handler.py
+++ b/voc-datalake/lambda/agents/conductor/handler.py
@@ -484,7 +484,8 @@
     and a plan's execution input never names a workspace (shared/plans_store.py ``launch_plan``), so its states
     always carry ``run_scope: {}``."""
     if action not in _FAILURE_RECORDERS:
-        store.bind_scope(run_scope(event_scope(event)))
+        run_scope(event_scope(event))  # voc-eval3 break: checked, not bound
+        store.bind_scope(None)
         return True
     named, workspace = _recorder_scope(event)
     store.bind_scope(_recorder_binding(workspace))
```

## Red

```
collected 1 item
voc-datalake/lambda/agents/test/test_state_machine_run_scope.py F        [100%]
voc-datalake/lambda/agents/test/test_state_machine_run_scope.py:200: in test_the_conductor_binds_the_runs_workspace_first
E   AssertionError: assert [call.bind_scope(None)] == [call.bind_sc...Y4A5B6C7D8'))]
E     
E     At index 0 diff: call.bind_scope(None) != call.bind_scope(WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'))
E     Use -v to get more diff
FAILED voc-datalake/lambda/agents/test/test_state_machine_run_scope.py::TestTheEngineeringScopesWorkspace::test_the_conductor_binds_the_runs_workspace_first
========================= 1 failed, 1 warning in 0.20s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/agents/test/test_state_machine_run_scope.py .        [100%]
========================= 1 passed, 1 warning in 0.16s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/test/test_state_machine_run_scope.py .        [100%]
========================= 1 passed, 1 warning in 0.16s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/test/test_state_machine_run_scope.py .        [100%]
========================= 1 passed, 1 warning in 0.16s =========================
```

## Reasons

`test_the_conductor_binds_the_runs_workspace_first`: as its name says. Real path: the agents' run store, the Agents API through its handler, the conductor's and the runtime's scope gates, over moto's tables (Step Functions a stand-in); nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8), for its own evaluator, voc-eval3: train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00-fix (at eaeea185b, tree 08b1f94e): train 7.617.00-fix edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
