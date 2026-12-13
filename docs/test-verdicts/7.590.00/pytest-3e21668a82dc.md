---
item: 7.590.00
test: voc-datalake/lambda/api/test/test_cross_workspace_switch_on.py::test_the_engineering_gate_hides_exactly_the_engineering_routes_from_the_scan
digest: 9204975a06dfe2a99d4b974fd8ed52cb0b344ba505483009ed221fde7d235831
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
voc-datalake/lambda/api/test/test_cross_workspace_switch_on.py:687: in test_the_engineering_gate_hides_exactly_the_engineering_routes_from_the_scan
E   AssertionError: assert [('agents_eng...ublish'), ...] == [('agents_eng...ublish'), ...]
E     
E     At index 34 diff: ('agents_handler.py', 'DELETE /agents/engineering/connections/<connection_id>') != ('agents_engineering_token_routes.py', 'POST /agents/engineering/token-connections')
E     Right contains 2 more items, first extra item: ('agents_handler.py', 'PUT /agents/engineering/connections/<connection_id>/issues')
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_cross_workspace_switch_on.py::test_the_engineering_gate_hides_exactly_the_engineering_routes_from_the_scan
======================== 1 failed, 1 warning in 11.14s =========================
```

## Green

After `agents_engineering_token_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_cross_workspace_switch_on.py .         [100%]
======================== 1 passed, 1 warning in 11.15s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_cross_workspace_switch_on.py .         [100%]
======================== 1 passed, 1 warning in 10.96s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_cross_workspace_switch_on.py .         [100%]
======================== 1 passed, 1 warning in 10.79s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The engineering gate hides exactly the engineering routes from the scan.
- **Real path.** The real engineering gate, routes, Agents API, heartbeat, MCP handler and run store (lambda/shared/engineering_gate.py, api/agents_handler.py, agents/heartbeat, api/mcp_global_handler.py) run over moto's tables with the projects seam's own resolver; only the clock, the directory and the code host are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the engineering token routes' store no longer goes through the engineering gate), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.590.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on 7699e38e3, 9bf2da5b5 and 4af849ce8 (as 7.602.00, then 7.590.00), on this same break.
