---
item: 7.590.00
test: voc-datalake/lambda/shared/test/test_engineering_gate.py::TestOnceTheScopeIsDefaultsId::test_the_mcp_operation_with_another_workspaces_header_is_refused
digest: 57228935eb4ffaaeac5fb5814aa5f72abdd5957bc0697d61cb9b55f1864c322d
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_engineering_gate.py::TestOnceTheScopeIsDefaultsId::test_the_mcp_operation_with_another_workspaces_header_is_refused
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
voc-datalake/lambda/shared/test/test_engineering_gate.py F               [100%]
voc-datalake/lambda/shared/test/test_engineering_gate.py:103: in test_the_mcp_operation_with_another_workspaces_header_is_refused
E   Failed: DID NOT RAISE ConflictError
FAILED voc-datalake/lambda/shared/test/test_engineering_gate.py::TestOnceTheScopeIsDefaultsId::test_the_mcp_operation_with_another_workspaces_header_is_refused
========================= 1 failed, 1 warning in 0.38s =========================
```

## Green

After `engineering_gate.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_engineering_gate.py .               [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_engineering_gate.py .               [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_engineering_gate.py .               [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

## Reasons

- **Tests the item.** The mcp operation with another workspaces header is refused.
- **Real path.** The real engineering gate, routes, Agents API, heartbeat, MCP handler and run store (lambda/shared/engineering_gate.py, api/agents_handler.py, agents/heartbeat, api/mcp_global_handler.py) run over moto's tables with the projects seam's own resolver; only the clock, the directory and the code host are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (once the scope is default's id, the MCP one-operation pass no longer checks that the request names default, so a token sending another workspace's header acts on default's engineering runs), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.590.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on 7699e38e3, 9bf2da5b5 and 4af849ce8 (as 7.602.00, then 7.590.00), on this same break.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
