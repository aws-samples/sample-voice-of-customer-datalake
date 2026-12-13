---
item: 7.590.00
test: voc-datalake/lambda/api/test/test_cross_workspace_routes.py::test_a_scoped_only_helper_resolves_only_once_its_scope_is_set
digest: b8e532f01e45d3c2d36fb17a9a37328fd045f4bc21362fd60470a77370c67382
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h/author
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_cross_workspace_routes.py::test_a_scoped_only_helper_resolves_only_once_its_scope_is_set
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

Once the scope is default's id, the MCP one-operation pass no longer checks that the request names default, so a token sending another workspace's header acts on default's engineering runs.

```diff
diff --git a/voc-datalake/lambda/shared/engineering_gate.py b/voc-datalake/lambda/shared/engineering_gate.py
--- a/voc-datalake/lambda/shared/engineering_gate.py
+++ b/voc-datalake/lambda/shared/engineering_gate.py
@@ -41,7 +41,7 @@
     caller = caller_from_event(event)
     own = deployment_freeze_routes.engineering_workspace()
     if op is not None and caller.delegated and not caller.agent_id and delegated_op_allowed(
-            claims_from_event(event), op) and (own is None or deployment_freeze.named_workspace(event) == own):
+            claims_from_event(event), op):  # voc-eval break
         return caller
     if own is None:
         require_admin_caller(caller)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_cross_workspace_routes.py F            [100%]
voc-datalake/lambda/api/test/test_cross_workspace_routes.py:623: in test_a_scoped_only_helper_resolves_only_once_its_scope_is_set
E   AssertionError: ['caller_from_event', 'claims_from_event', 'delegated_op_allowed', 'engineering_workspace', 'require_admin_caller']
E   assert {'caller_from...admin_caller'} == {'caller_from...admin_caller'}
E     
E     Extra items in the right set:
E     'named_workspace'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_cross_workspace_routes.py::test_a_scoped_only_helper_resolves_only_once_its_scope_is_set
========================= 1 failed, 1 warning in 0.60s =========================
```

## Green

After `engineering_gate.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_cross_workspace_routes.py .            [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_cross_workspace_routes.py .            [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_cross_workspace_routes.py .            [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A scoped only helper resolves only once its scope is set.
- **Real path.** The real engineering gate, routes, Agents API, heartbeat, MCP handler and run store (lambda/shared/engineering_gate.py, api/agents_handler.py, agents/heartbeat, api/mcp_global_handler.py) run over moto's tables with the projects seam's own resolver; only the clock, the directory and the code host are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (once the scope is default's id, the MCP one-operation pass no longer checks that the request names default, so a token sending another workspace's header acts on default's engineering runs), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.590.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on 7699e38e3, 9bf2da5b5 and 4af849ce8 (as 7.602.00, then 7.590.00), on this same break.
