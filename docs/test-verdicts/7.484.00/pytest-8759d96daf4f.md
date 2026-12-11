---
item: 7.484.00
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestATickWithTheEngineeringScopeSet::test_an_engineering_agent_in_the_workspace_is_skipped_named_and_never_started
digest: 3252378a5102e46d65e1954e6a217dbf3c9a89805d16f5228553daeb1192507b
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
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

3g3-r2d: the six follow-ups the carries of 7.470.00 to 7.472.00 (3g3-r2a, r2b and r2c) deferred to their author.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestATickWithTheEngineeringScopeSet::test_an_engineering_agent_in_the_workspace_is_skipped_named_and_never_started
```

## Break

In `voc-datalake/lambda/agents/heartbeat/handler.py`, `if workspace is not None and store.is_engineering_agent(agent):` became `if False:  # voc-eval3 break`. In my scratch tree at train 32's frozen sha (07e3d7e4e, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/agents/heartbeat/handler.py b/voc-datalake/lambda/agents/heartbeat/handler.py
--- a/voc-datalake/lambda/agents/heartbeat/handler.py
+++ b/voc-datalake/lambda/agents/heartbeat/handler.py
@@ -474,7 +474,7 @@
 def process_agent(table: Any, agent: Mapping[str, Any], ctx: Context) -> str:
     """One agent's tick, in the pass's scope (``ctx.workspace``); the outcome (``started`` or a skip reason)."""
     workspace = ctx.workspace
-    if workspace is not None and store.is_engineering_agent(agent):
+    if False:  # voc-eval3 break
         # (3g3-r2d) the engineering agents are the deployment's (their runs start on its keys, shared/
         # engineering_agent_runs.py): one in the run scope's workspace is never healed, woken or started there.
         return store.record_skip(table, agent, ENGINEERING_NOT_IN_WORKSPACE, workspace=workspace)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestATickWithTheEngineeringScopeSet.test_an_engineering_agent_in_the_workspace_is_skipped_named_and_never_started _
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py:117: in test_an_engineering_agent_in_the_workspace_is_skipped_named_and_never_started
    assert hb.run_heartbeat(_context(), now=NOW)['outcomes'] == {hb.ENGINEERING_NOT_IN_WORKSPACE: 1}
E   AssertionError: assert {'not_due': 1} == {'engineering...workspace': 1}
E     
E     Left contains 1 more item:
E     {'not_due': 1}
E     Right contains 1 more item:
E     {'engineering_not_in_workspace': 1}
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"get_raw_categories_config:595","message":"Loaded 2 categories from settings","timestamp":"2026-12-11 12:00:00,389+0000","service":"test-voc","workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"get_raw_categories_config:595","message":"Loaded 2 categories from settings","timestamp":"2026-12-11 12:00:00,395+0000","service":"test-voc","workspace_id":"UNATTRIBUTED"}
{"level":"INFO","location":"run_heartbeat:593","message":"Agent heartbeat finished","timestamp":"2026-12-11 12:00:00,400+0000","service":"test-voc","evaluated":1,"started":0,"outcomes":{"not_due":1},"workspace_id":"UNATTRIBUTED"}
------------------------------ Captured log call -------------------------------
INFO     test-voc:api.py:595 Loaded 2 categories from settings
INFO     test-voc:api.py:595 Loaded 2 categories from settings
INFO     test-voc:handler.py:593 Agent heartbeat finished
=========================== short test summary info ============================
FAILED voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestATickWithTheEngineeringScopeSet::test_an_engineering_agent_in_the_workspace_is_skipped_named_and_never_started
============================== 1 failed in 0.49s ===============================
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

voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py .  [100%]

============================== 1 passed in 0.48s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py .  [100%]

============================== 1 passed in 0.46s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py .  [100%]

============================== 1 passed in 0.46s ===============================
```

## Reasons

3g3-r2d: the engineering agents are the deployment's; one found in default's workspace is skipped there, named, its engineering flow never readied or started. Real path: the Agents API through its handler (api/agents_handler.py) and the heartbeat's own tick (agents/heartbeat/handler.py) over moto's tables, the membership read through the workspace's own store; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helper's patch over 2565b54ca (voc-eval3's 00:0x (12-09) line in voc-lead.md), its breaks run again here; judged as a fix: red with the fix reverted.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
