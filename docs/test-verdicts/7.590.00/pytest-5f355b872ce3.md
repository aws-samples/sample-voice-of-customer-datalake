---
item: 7.590.00
test: voc-datalake/lambda/api/test/test_mcp_global_handler_mutation.py::TestToolGating::test_in_default_the_minter_is_one_of_defaults_admins_now[admin-True]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_mcp_global_handler_mutation.py::TestToolGating::test_in_default_the_minter_is_one_of_defaults_admins_now[admin-True]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

The minter's role in default is read with their username instead of their sub, so it reads no member (or another person's row).

```diff
diff --git a/voc-datalake/lambda/api/mcp_global_handler.py b/voc-datalake/lambda/api/mcp_global_handler.py
--- a/voc-datalake/lambda/api/mcp_global_handler.py
+++ b/voc-datalake/lambda/api/mcp_global_handler.py
@@ -435,7 +435,7 @@
     role and the workspace's status, all the role may read there), since the deployment's group grants nothing there
     (TENETS.md tenet 6)."""
     if tool is not None and _engineering_in_its_scope(tool, row):
-        minter = row.get('created_by')
+        minter = row.get('created_by_username')  # voc-eval break
         if not isinstance(minter, str) or not minter:
             return False
         try:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_mcp_global_handler_mutation.py F       [100%]
voc-datalake/lambda/api/test/test_mcp_global_handler_mutation.py:712: in test_in_default_the_minter_is_one_of_defaults_admins_now
E   AssertionError: expected call not found.
E   Expected: current_role_by_status('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'sub-ada')
E     Actual: current_role_by_status('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'alice')
E   
E   pytest introspection follows:
E   
E   Args:
E   assert ('ws_01JC3Q8Z...7D8', 'alice') == ('ws_01JC3Q8Z...8', 'sub-ada')
E     
E     At index 1 diff: 'alice' != 'sub-ada'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_mcp_global_handler_mutation.py::TestToolGating::test_in_default_the_minter_is_one_of_defaults_admins_now[admin-True]
========================= 1 failed, 1 warning in 0.50s =========================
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
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_mcp_global_handler_mutation.py .       [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

## Reasons

- **Tests the item.** In default the minter is one of defaults admins now.
- **Real path.** The real engineering gate, routes, Agents API, heartbeat, MCP handler and run store (lambda/shared/engineering_gate.py, api/agents_handler.py, agents/heartbeat, api/mcp_global_handler.py) run over moto's tables with the projects seam's own resolver; only the clock, the directory and the code host are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the minter's role in default is read with their username instead of their sub, so it reads no member (or another person's row)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.590.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on 7699e38e3, 9bf2da5b5 and 4af849ce8 (as 7.602.00, then 7.590.00), on this same break.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
