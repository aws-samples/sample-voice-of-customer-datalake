---
item: 7.590.00
test: voc-datalake/lambda/shared/test/test_engineering_routes_in_default.py::TestOnceTheScopeIsDefaultsId::test_another_family_moved_even_keeps_its_409
digest: dfd0572b753845739eea2f53f0313af0e3532e011bf9f98f77bc1e63e54385d7
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: a4c747b4d
tree: 8411108793cc568efc9a126b3a6130e0ff5d6ec7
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_engineering_routes_in_default.py::TestOnceTheScopeIsDefaultsId::test_another_family_moved_even_keeps_its_409
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

Once the scope is default's id, every moved-even route (feature-request promote too) answers with the engineering sentence, so other families' 409 tell the user the wrong thing.

```diff
diff --git a/voc-datalake/lambda/shared/deployment_freeze_routes.py b/voc-datalake/lambda/shared/deployment_freeze_routes.py
--- a/voc-datalake/lambda/shared/deployment_freeze_routes.py
+++ b/voc-datalake/lambda/shared/deployment_freeze_routes.py
@@ -562,7 +562,7 @@
 def moved_message(route: str) -> str | None:
     """The 409's sentence for a route moved even with a header (its group's; the engineering agents' points to
     default once the scope is its id), else None (the class's own)."""
-    if route in _ENGINEERING_KEYS and engineering_workspace() is not None:
+    if engineering_workspace() is not None:  # voc-eval break
         return ENGINEERING_IN_DEFAULT_MESSAGE
     placement = _MOVED_EVEN.get(route)
     return (placement.message or None) if placement is not None else None
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_engineering_routes_in_default.py F  [100%]
voc-datalake/lambda/shared/test/test_engineering_routes_in_default.py:106: in test_another_family_moved_even_keeps_its_409
E   AssertionError: assert (409, 'moved_...t workspace.') == (409, 'moved_...ter release.')
E     
E     At index 2 diff: 'This deployment has moved into its default workspace, and the engineering agents are there now: open them in the default workspace.' != 'This deployment has moved into its default workspace, and Promote is not open there yet: it comes back in a later release.'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_engineering_routes_in_default.py::TestOnceTheScopeIsDefaultsId::test_another_family_moved_even_keeps_its_409
========================= 1 failed, 1 warning in 0.42s =========================
```

## Green

After `deployment_freeze_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_engineering_routes_in_default.py .  [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_engineering_routes_in_default.py .  [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_engineering_routes_in_default.py .  [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

## Reasons

- **Tests the item.** Another family moved even keeps its 409.
- **Real path.** The real engineering gate, routes, Agents API, heartbeat, MCP handler and run store (lambda/shared/engineering_gate.py, api/agents_handler.py, agents/heartbeat, api/mcp_global_handler.py) run over moto's tables with the projects seam's own resolver; only the clock, the directory and the code host are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (once the scope is default's id, every moved-even route (feature-request promote too) answers with the engineering sentence, so other families' 409 tell the user the wrong thing), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.590.00 (at ad1817090, tree 2f3f8877), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on 7699e38e3, 9bf2da5b5 and 4af849ce8 (as 7.602.00, then 7.590.00), on this same break.
- **Judged again** by voc-eval/248 on voc-lead's train 7.618.00 (at 0e0dec2a1, tree 15c13dce): train 7.618.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.619.00 (at d127bfa7c, tree b604a50a): train 7.619.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.619.00-2 (at a4c747b4d, tree 84111087): train 7.619.00-2 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
