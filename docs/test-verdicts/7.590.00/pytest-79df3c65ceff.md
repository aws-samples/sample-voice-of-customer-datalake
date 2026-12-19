---
item: 7.590.00
test: voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_an_engineering_agent_with_no_current_owner_is_turned_on_by_defaults_admin[enable-ownerless]
digest: 598e538a7f504f19944c936ca2a3ec92d51f91483642e4b2d1f3b71233b045cb
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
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

3g3-c Option A's rest, slice 3: the engineering agents in default after the move (docs/multi-workspace.md, 3g3-c; the route split's "until 3g3-c"). Nothing changes while the engineering scope is the literal `default` but three things that were wrong already: an engineering call from the web app or MCP inside a workspace no longer sends that workspace's header (with the projects seam on it answered 409 `not_per_workspace_yet`), M2's `agents` step copies the engineering agents and flows instead of refusing them, and a token minted in a workspace is no longer offered the engineering tools. Once M3's step 7 deploy makes the scope default's id (`-c engineeringWorkspace`), the engineering agents act in default, for default's admins.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_an_engineering_agent_with_no_current_owner_is_turned_on_by_defaults_admin[enable-ownerless]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

Turning an engineering agent on (POST enable) runs the owner check again, so one with no current owner in default is never turned on.

```diff
diff --git a/voc-datalake/lambda/api/agents_handler.py b/voc-datalake/lambda/api/agents_handler.py
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -707,7 +707,7 @@
     if enabled:
         _refuse_engineering_in_workspace(agent, context)
     change: dict[str, Any] = {'enabled': enabled, **(_owner_when_turned_on(agent, caller) if enabled else {})}
-    if enabled and agent.get('enabled') is not True and not store.is_engineering_agent(agent):
+    if enabled and agent.get('enabled') is not True:  # voc-eval break
         # (3g3-r2d) in the run scope's workspace an owner who left is refused (409 OWNER_LEFT), as at a run's start,
         # never kept: an agent with no owner takes its enabler (7.462.00), any other has its owner chosen again. Only
         # when it turns the agent on (3g3-r2e), as ``update_agent`` checks: one already on is the same write either way.
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_workspace.py F                  [100%]
voc-datalake/lambda/api/test/test_agents_workspace.py:409: in test_an_engineering_agent_with_no_current_owner_is_turned_on_by_defaults_admin
E   AssertionError: assert (409, 'agent_..., False, None) == (200, None, True, 'sub-wendy')
E     
E     At index 0 diff: 409 != 200
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_an_engineering_agent_with_no_current_owner_is_turned_on_by_defaults_admin[enable-ownerless]
========================= 1 failed, 1 warning in 0.77s =========================
```

## Green

After `agents_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_workspace.py .                  [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_workspace.py .                  [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_workspace.py .                  [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

## Reasons

- **Tests the item.** An engineering agent with no current owner is turned on by defaults admin.
- **Real path.** The real engineering gate, routes, Agents API, heartbeat, MCP handler and run store (lambda/shared/engineering_gate.py, api/agents_handler.py, agents/heartbeat, api/mcp_global_handler.py) run over moto's tables with the projects seam's own resolver; only the clock, the directory and the code host are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (turning an engineering agent on (POST enable) runs the owner check again, so one with no current owner in default is never turned on), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.590.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on 7699e38e3, 9bf2da5b5 and 4af849ce8 (as 7.602.00, then 7.590.00), on this same break.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
