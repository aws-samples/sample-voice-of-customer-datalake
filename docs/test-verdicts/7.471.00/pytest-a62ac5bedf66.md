---
item: 7.471.00
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestATickWithoutTheSetting::test_is_the_deployment_s_alone_and_never_reads_a_workspace
digest: e698492ff8d3688506d10c9b2ef397a749f2629d36d24f56872cfa3f3c348e8f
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

3g3-r2b: the agents' heartbeat wakes default's agents in default's workspace (on 7.470.00, r2a).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestATickWithoutTheSetting::test_is_the_deployment_s_alone_and_never_reads_a_workspace
```

## Break

In `voc-datalake/lambda/agents/heartbeat/handler.py`, `(nothing)` became `is_current_member('ws_00000000000000000000000000', str(agent.get('owner_sub')))  # voc-eval3 break`. In my scratch tree at train 29's frozen sha (e1b8b3850, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/agents/heartbeat/handler.py b/voc-datalake/lambda/agents/heartbeat/handler.py
index 1cde3e818..6b5a214dc 100644
--- a/voc-datalake/lambda/agents/heartbeat/handler.py
+++ b/voc-datalake/lambda/agents/heartbeat/handler.py
@@ -514,6 +514,7 @@ def _owner_left(agent: Mapping[str, Any], workspace: WorkspaceScope | None) -> s
     workspace's current members (shared/request_workspace.py ``is_current_member``, strongly consistent); None for the
     deployment's agents, as before."""
     if workspace is None:
+        is_current_member('ws_00000000000000000000000000', str(agent.get('owner_sub')))  # voc-eval3 break
         return None
     owner = agent.get('owner_sub')
     return None if isinstance(owner, str) and owner and is_current_member(workspace.ws, owner) else OWNER_NOT_A_MEMBER
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ TestATickWithoutTheSetting.test_is_the_deployment_s_alone_and_never_reads_a_workspace _
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py:118: in test_is_the_deployment_s_alone_and_never_reads_a_workspace
    membership.assert_not_called()
E   AssertionError: Expected 'is_current_member' to not have been called. Called 1 times.
E   Calls: [call('ws_00000000000000000000000000', 'sub-owner')].

FAILED voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestATickWithoutTheSetting::test_is_the_deployment_s_alone_and_never_reads_a_workspace
========================= 1 failed, 10 passed in 1.00s =========================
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

============================== 1 passed in 0.43s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py .  [100%]

============================== 1 passed in 0.43s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py .  [100%]

============================== 1 passed in 0.42s ===============================
```

## Reasons

`test_is_the_deployment_s_alone_and_never_reads_a_workspace`: as its name says. Real path: the agents' heartbeat's own tick (agents/heartbeat/handler.py) over moto's tables, the membership read a stand-in where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
