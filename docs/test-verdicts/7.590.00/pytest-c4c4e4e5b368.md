---
item: 7.590.00
test: voc-datalake/lambda/api/test/test_engineering_agents_scope.py::TestWhereTheyAre::test_before_the_step_7_deploy_the_deployment_holds_them
digest: 36d45b3a846699d473afc580f8fda833def67250ea0898cc455ec994a3d8127e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: ad1817090
tree: 2f3f88774a5a5b7d445ebcc94decbb8d3e8bf17c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_engineering_agents_scope.py::TestWhereTheyAre::test_before_the_step_7_deploy_the_deployment_holds_them
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

Before the step 7 deploy runs_in_scope says every workspace is the engineering agents' scope, so an engineering agent can be kept in any workspace while its runs start on the deployment's keys.

```diff
diff --git a/voc-datalake/lambda/shared/agent_runs_scope.py b/voc-datalake/lambda/shared/agent_runs_scope.py
--- a/voc-datalake/lambda/shared/agent_runs_scope.py
+++ b/voc-datalake/lambda/shared/agent_runs_scope.py
@@ -41,7 +41,7 @@
     """Whether ``ws`` (None: the deployment's) is the engineering agents' scope (``runs_workspace``: the deployment's
     before the cut-over's step 7 deploy, the engineering scope's workspace after; 3g3-c slice 3)."""
     own = runs_workspace()
-    return (own.ws if own is not None else None) == ws
+    return own is None or own.ws == ws  # voc-eval break
 
 
 def run_scope(workspace: WorkspaceScope | None) -> WorkspaceScope | None:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_engineering_agents_scope.py F          [100%]
voc-datalake/lambda/api/test/test_engineering_agents_scope.py:47: in test_before_the_step_7_deploy_the_deployment_holds_them
E   AssertionError: assert not True
E    +  where True = <function _engineering_here at 0xecfb41ca61f0>(WorkspaceContext(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', role='admin', name='Default', slug='default', platform_admin=False, sub='', member_role='admin'))
E    +    where <function _engineering_here at 0xecfb41ca61f0> = agents_handler._engineering_here
E    +    and   WorkspaceContext(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', role='admin', name='Default', slug='default', platform_admin=False, sub='', member_role='admin') = _context('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
FAILED voc-datalake/lambda/api/test/test_engineering_agents_scope.py::TestWhereTheyAre::test_before_the_step_7_deploy_the_deployment_holds_them
========================= 1 failed, 1 warning in 0.49s =========================
```

## Green

After `agent_runs_scope.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_engineering_agents_scope.py .          [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_engineering_agents_scope.py .          [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_engineering_agents_scope.py .          [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Before the step 7 deploy the deployment holds them.
- **Real path.** The real engineering gate, routes, Agents API, heartbeat, MCP handler and run store (lambda/shared/engineering_gate.py, api/agents_handler.py, agents/heartbeat, api/mcp_global_handler.py) run over moto's tables with the projects seam's own resolver; only the clock, the directory and the code host are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (before the step 7 deploy runs_in_scope says every workspace is the engineering agents' scope, so an engineering agent can be kept in any workspace while its runs start on the deployment's keys), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.590.00 (at ad1817090, tree 2f3f8877), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on 7699e38e3, 9bf2da5b5 and 4af849ce8 (as 7.602.00, then 7.590.00), on this same break.
