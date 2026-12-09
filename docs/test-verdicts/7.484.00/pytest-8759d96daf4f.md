---
item: 7.484.00
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestATickWithTheEngineeringScopeSet::test_an_engineering_agent_in_the_workspace_is_skipped_named_and_never_started
digest: ba42a19cc335a09748347b730c8c5cd496e4a512b31c31604cc2fcd1bc0fde6f
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
sha: 07e3d7e4e7f261809d503767955457a370dd4239
tree: dac327d677bc536736b42a70f0c6da6edd83d7b7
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

The test file run on this break; its section, red at its own assertion:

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

FAILED voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestATickWithTheEngineeringScopeSet::test_an_engineering_agent_in_the_workspace_is_skipped_named_and_never_started
========================= 1 failed, 11 passed in 1.55s =========================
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

voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py .  [100%]

============================== 1 passed in 0.75s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py .  [100%]

============================== 1 passed in 0.53s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py .  [100%]

============================== 1 passed in 1.04s ===============================
```

## Reasons

3g3-r2d: the engineering agents are the deployment's; one found in default's workspace is skipped there, named, its engineering flow never readied or started. Real path: the Agents API through its handler (api/agents_handler.py) and the heartbeat's own tick (agents/heartbeat/handler.py) over moto's tables, the membership read through the workspace's own store; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helper's patch over 2565b54ca (voc-eval3's 00:0x (12-09) line in voc-lead.md), its breaks run again here; judged as a fix: red with the fix reverted.
