---
item: 7.590.00
test: voc-datalake/lambda/api/test/test_route_split_server.py::test_my_workspaces_names_the_engineering_agents_workspace_to_its_member[scope-and-member]
digest: f8564ece57c798a1fba7ccb90a53042e83a3ccfda8c48726fdc6575912966d20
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_route_split_server.py::test_my_workspaces_names_the_engineering_agents_workspace_to_its_member[scope-and-member]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

GET /me/workspaces compares the engineering workspace with a field the rows do not carry, so no member is ever told it and the web app keeps sending engineering calls without the header.

```diff
diff --git a/voc-datalake/lambda/api/workspaces_handler.py b/voc-datalake/lambda/api/workspaces_handler.py
--- a/voc-datalake/lambda/api/workspaces_handler.py
+++ b/voc-datalake/lambda/api/workspaces_handler.py
@@ -295,7 +295,7 @@
     # 3g3-c slice 3b: the engineering agents' workspace (default's, from M3's step 7 deploy), to a member of it, so the
     # web app names it on their calls (api/client.ts); absent before, or for anyone else.
     engineering = deployment_freeze_routes.engineering_workspace()
-    named = engineering if any(row.get('id') == engineering for row in workspaces) else None
+    named = engineering if any(row.get('workspace_id') == engineering for row in workspaces) else None  # voc-eval break
     required = project_request_scope.RESOLVE or moved
     return {'workspaces': workspaces, **({'workspaces_required': True} if required else {}),
             **({'deployment_moved': True} if moved else {}),
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_server.py F                [100%]
voc-datalake/lambda/api/test/test_route_split_server.py:63: in test_my_workspaces_names_the_engineering_agents_workspace_to_its_member
E   AssertionError: assert (200, None) == (200, 'ws_01J...X2Y4A5B6C7D8')
E     
E     At index 1 diff: None != 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_route_split_server.py::test_my_workspaces_names_the_engineering_agents_workspace_to_its_member[scope-and-member]
========================= 1 failed, 1 warning in 0.68s =========================
```

## Green

After `workspaces_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_server.py .                [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_server.py .                [100%]
========================= 1 passed, 1 warning in 0.65s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_server.py .                [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** My workspaces names the engineering agents workspace to its member.
- **Real path.** The real engineering gate, routes, Agents API, heartbeat, MCP handler and run store (lambda/shared/engineering_gate.py, api/agents_handler.py, agents/heartbeat, api/mcp_global_handler.py) run over moto's tables with the projects seam's own resolver; only the clock, the directory and the code host are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (gET /me/workspaces compares the engineering workspace with a field the rows do not carry, so no member is ever told it and the web app keeps sending engineering calls without the header), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.590.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on 7699e38e3, 9bf2da5b5 and 4af849ce8 (as 7.602.00, then 7.590.00), on this same break.
