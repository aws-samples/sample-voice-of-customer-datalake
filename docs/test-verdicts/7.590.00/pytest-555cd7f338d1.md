---
item: 7.590.00
test: voc-datalake/lambda/api/test/test_mcp_global_handler_mutation.py::TestToolGating::test_another_tool_is_never_held_to_the_engineering_scope
digest: 7e7b855ecdc6df018caea6349f1490ce8da2510e3b36958be5c1aa954a45bca9
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_mcp_global_handler_mutation.py::TestToolGating::test_another_tool_is_never_held_to_the_engineering_scope
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

Engineering_offered no longer exempts the non-engineering tools, so every tool of a workspace token is hidden and refused.

```diff
diff --git a/voc-datalake/lambda/api/mcp_global_handler.py b/voc-datalake/lambda/api/mcp_global_handler.py
--- a/voc-datalake/lambda/api/mcp_global_handler.py
+++ b/voc-datalake/lambda/api/mcp_global_handler.py
@@ -481,9 +481,7 @@
     scope's own once that scope is default's id (shared/deployment_freeze_routes.py ``engineering_workspace``: the
     step 7 deploy). Another workspace's token sends its header, which the engineering routes answer 409 (with the
     projects seam on, and after the move), so it is neither offered nor allowed. Every other tool: True."""
-    if not tool.engineering_op:
-        return True
-    own, workspace = deployment_freeze_routes.engineering_workspace(), gt.token_workspace(row)
+    own, workspace = deployment_freeze_routes.engineering_workspace(), gt.token_workspace(row)  # voc-eval break
     return workspace is None if own is None else workspace == own
 #: A token made outside any workspace once the deployment has moved into default (the route split, slice D; the
 #: owner's question 13, 2026-12-10 23:23): what it would read are the deployment's old keys, no longer current, so
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_mcp_global_handler_mutation.py F       [100%]
voc-datalake/lambda/api/test/test_mcp_global_handler_mutation.py:785: in test_another_tool_is_never_held_to_the_engineering_scope
E   AssertionError: assert False is True
E    +  where False = <function engineering_offered at 0xea6b780d01a0>(GlobalTool(name='projects_list', title='List projects', description='List the research projects you can see: names and...d_route=False, workspace_wide=False, pinned_shape=<function _pinned_project_list at 0xea6b7852d4e0>, engineering_op=''), {'pk': 'MCPGTOKEN', 'sk': 'TOKEN#tok_9c78459055aad37d', 'token_id': 'tok_9c78459055aad3
E    +    where <function engineering_offered at 0xea6b780d01a0> = h.engineering_offered
FAILED voc-datalake/lambda/api/test/test_mcp_global_handler_mutation.py::TestToolGating::test_another_tool_is_never_held_to_the_engineering_scope
========================= 1 failed, 1 warning in 0.52s =========================
```

## Green

After `mcp_global_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_mcp_global_handler_mutation.py .       [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_mcp_global_handler_mutation.py .       [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_mcp_global_handler_mutation.py .       [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

## Reasons

- **Tests the item.** Another tool is never held to the engineering scope.
- **Real path.** The real engineering gate, routes, Agents API, heartbeat, MCP handler and run store (lambda/shared/engineering_gate.py, api/agents_handler.py, agents/heartbeat, api/mcp_global_handler.py) run over moto's tables with the projects seam's own resolver; only the clock, the directory and the code host are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (engineering_offered no longer exempts the non-engineering tools, so every tool of a workspace token is hidden and refused), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.590.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on 7699e38e3, 9bf2da5b5 and 4af849ce8 (as 7.602.00, then 7.590.00), on this same break.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
