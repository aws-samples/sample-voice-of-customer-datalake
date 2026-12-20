---
item: 7.590.00
test: voc-datalake/lambda/api/test/test_cross_workspace_switch_on.py::test_the_engineering_gate_hides_exactly_the_engineering_routes_from_the_scan
digest: b6a467d13ed1400fd3c1ba4f756aeee1df4a3df43dbbc6b0d739ad1c208f6df0
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h/author
sha: 0e0dec2a1
tree: 15c13dce748602ac6a6f483aafdfccd747c4875f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_cross_workspace_switch_on.py::test_the_engineering_gate_hides_exactly_the_engineering_routes_from_the_scan
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

The engineering token routes' store no longer goes through the engineering gate.

```diff
diff --git a/voc-datalake/lambda/shared/agents_engineering_token_routes.py b/voc-datalake/lambda/shared/agents_engineering_token_routes.py
--- a/voc-datalake/lambda/shared/agents_engineering_token_routes.py
+++ b/voc-datalake/lambda/shared/agents_engineering_token_routes.py
@@ -50,7 +50,7 @@
     anyone but an administrator acting for themselves."""
     _engineering_on()
     caller = caller_from_event(app.current_event.raw_event)
-    require_engineering_admin(app.current_event.raw_event)
+    pass  # voc-eval break
     from engineering.connectors.connections import (
         PARAMETER_KEY_ENV,
         PARAMETER_PREFIX_ENV,
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_cross_workspace_switch_on.py F         [100%]
voc-datalake/lambda/api/test/test_cross_workspace_switch_on.py:710: in test_the_engineering_gate_hides_exactly_the_engineering_routes_from_the_scan
E   AssertionError: assert [('agents_eng...ro-key'), ...] == [('agents_eng...ro-key'), ...]
E     
E     At index 40 diff: ('agents_handler.py', 'DELETE /agents/engineering/connections/<connection_id>') != ('agents_engineering_token_routes.py', 'POST /agents/engineering/token-connections')
E     Right contains 2 more items, first extra item: ('agents_handler.py', 'PUT /agents/engineering/connections/<connection_id>/issues')
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_cross_workspace_switch_on.py::test_the_engineering_gate_hides_exactly_the_engineering_routes_from_the_scan
======================== 1 failed, 1 warning in 12.17s =========================
```

## Green

After `agents_engineering_token_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_cross_workspace_switch_on.py .         [100%]
======================== 1 passed, 1 warning in 11.80s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_cross_workspace_switch_on.py .         [100%]
======================== 1 passed, 1 warning in 11.85s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_cross_workspace_switch_on.py .         [100%]
======================== 1 passed, 1 warning in 12.16s =========================
```

## Reasons

- **Tests the item.** The engineering gate hides exactly the engineering routes from the scan.
- **Real path.** The real engineering gate, routes, Agents API, heartbeat, MCP handler and run store (lambda/shared/engineering_gate.py, api/agents_handler.py, agents/heartbeat, api/mcp_global_handler.py) run over moto's tables with the projects seam's own resolver; only the clock, the directory and the code host are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the engineering token routes' store no longer goes through the engineering gate), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.590.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on 7699e38e3, 9bf2da5b5 and 4af849ce8 (as 7.602.00, then 7.590.00), on this same break.
- **Judged again** by voc-eval2/1 on tree 091c182f at 1745a8fdfcb99795c833856f5bb036d979acc1d7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 17:24 (7.613.00 carried as 1745a8fdf).
- **Judged again** by voc-eval/248 on voc-lead's train carry of 7.613.00 (at ab80989d4, tree 739adfa8), for its own evaluator, voc-eval2: train carry of 7.613.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.618.00 (at 0e0dec2a1, tree 15c13dce): train 7.618.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
