---
item: 7.590.00
test: voc-datalake/lambda/api/test/test_engineering_agents_scope.py::TestWhoARunActsAs::test_before_the_step_7_deploy_the_directory_says
digest: 36d45b3a846699d473afc580f8fda833def67250ea0898cc455ec994a3d8127e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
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

3g3-c Option A's rest, slice 3: the engineering agents in default after the move (docs/multi-workspace.md, 3g3-c; the route split's "until 3g3-c"). Nothing changes while the engineering scope is the literal `default` but three things that were wrong already: an engineering call from the web app or MCP inside a workspace no longer sends that workspace's header (with the projects seam on it answered 409 `not_per_workspace_yet`), M2's `agents` step copies the engineering agents and flows instead of refusing them, and a token minted in a workspace is no longer offered the engineering tools. Once M3's step 7 deploy makes the scope default's id (`-c engineeringWorkspace`), the engineering agents act in default, for default's admins.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_engineering_agents_scope.py::TestWhoARunActsAs::test_before_the_step_7_deploy_the_directory_says
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

Before the move the owner's directory re-check is asked with the sub as the username, so it checks the wrong account.

```diff
diff --git a/voc-datalake/lambda/agents/heartbeat/engineering.py b/voc-datalake/lambda/agents/heartbeat/engineering.py
--- a/voc-datalake/lambda/agents/heartbeat/engineering.py
+++ b/voc-datalake/lambda/agents/heartbeat/engineering.py
@@ -94,7 +94,7 @@
     workspace = runs_workspace()
     try:
         if workspace is None:
-            return plan_identity.is_current_admin(sub, username)
+            return plan_identity.is_current_admin(sub, sub)  # voc-eval break
         return plan_identity.is_current_account(sub, username) and _role_in(workspace.ws, sub) == WORKSPACE_ADMIN
     except plan_identity.DirectoryUnavailable as exc:
         raise DirectoryUnavailable(str(exc)) from exc
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_engineering_agents_scope.py F          [100%]
voc-datalake/lambda/api/test/test_engineering_agents_scope.py:154: in test_before_the_step_7_deploy_the_directory_says
E   AssertionError: expected call not found.
E   Expected: is_current_admin('sub-ada', 'ada')
E     Actual: is_current_admin('sub-ada', 'sub-ada')
E   
E   pytest introspection follows:
E   
E   Args:
E   assert ('sub-ada', 'sub-ada') == ('sub-ada', 'ada')
FAILED voc-datalake/lambda/api/test/test_engineering_agents_scope.py::TestWhoARunActsAs::test_before_the_step_7_deploy_the_directory_says
```

## Green

After `engineering.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_engineering_agents_scope.py .          [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_engineering_agents_scope.py .          [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_engineering_agents_scope.py .          [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Before the step 7 deploy the directory says.
- **Real path.** The real engineering gate, routes, Agents API, heartbeat, MCP handler and run store (lambda/shared/engineering_gate.py, api/agents_handler.py, agents/heartbeat, api/mcp_global_handler.py) run over moto's tables with the projects seam's own resolver; only the clock, the directory and the code host are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (before the move the owner's directory re-check is asked with the sub as the username, so it checks the wrong account), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.590.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on 7699e38e3, 9bf2da5b5 and 4af849ce8 (as 7.602.00, then 7.590.00), on this same break.
