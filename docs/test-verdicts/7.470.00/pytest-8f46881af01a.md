---
item: 7.470.00
test: voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_its_run_is_cancelled_in_its_own_keys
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_its_run_is_cancelled_in_its_own_keys
```

## Break

In `voc-datalake/lambda/api/agents_handler.py`, `if context is not None and not runs_in(scope_of(context)):` became `if context is not None:  # voc-eval3 break`. In my scratch tree at train 29's frozen sha (e1b8b3850, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/agents_handler.py b/voc-datalake/lambda/api/agents_handler.py
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -303,7 +303,7 @@
 def _refuse_runs_in_workspace(context: WorkspaceContext | None) -> None:
     """409 in a workspace for anything that would turn an agent on or touch a run (before any write), but the one
     workspace a run may be in (shared/agent_runs_scope.py ``runs_in``, 3g3-r2a: default's, the engineering scope)."""
-    if context is not None and not runs_in(scope_of(context)):
+    if context is not None:  # voc-eval3 break
         raise ConflictError(RUNS_NOT_IN_WORKSPACE, code=RUNS_NOT_IN_WORKSPACE_CODE)
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_workspace.py F                  [100%]
voc-datalake/lambda/api/test/test_agents_workspace.py:303: in test_its_run_is_cancelled_in_its_own_keys
E   assert 409 == 200
FAILED voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_its_run_is_cancelled_in_its_own_keys
========================= 1 failed, 1 warning in 0.77s =========================
```

## Green

After `agents_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_workspace.py .                  [100%]
========================= 1 passed, 1 warning in 0.73s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_workspace.py .                  [100%]
========================= 1 passed, 1 warning in 0.72s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_workspace.py .                  [100%]
========================= 1 passed, 1 warning in 0.73s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_its_run_is_cancelled_in_its_own_keys`: as its name says. Real path: the agents' run store, the Agents API through its handler, the conductor's and the runtime's scope gates, over moto's tables (Step Functions a stand-in); nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (10 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 58 (at ad1817090 with its staged landing fix, tree 87e705c5), for its own evaluator, voc-eval3: train 58 (7.582.00 to 7.591.00) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
