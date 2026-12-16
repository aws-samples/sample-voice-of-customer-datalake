---
item: 7.590.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_an_engineering_agent_and_its_flow_move_like_any_other
digest: 629990e12bdb8f4ce4b02474bf15fc5029db553442b9fbe38420a16ed562be5a
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_an_engineering_agent_and_its_flow_move_like_any_other
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

M2 copies an enabled engineering agent into default still enabled, so it can start runs before M3 opens it.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_agents.py b/voc-datalake/scripts/workspaces/migration_agents.py
--- a/voc-datalake/scripts/workspaces/migration_agents.py
+++ b/voc-datalake/scripts/workspaces/migration_agents.py
@@ -121,7 +121,7 @@
     ``migration_paused`` (when and by whom it was paused) for 3g3-r to restore with it; no history row is written for
     either (the copy's ``migrated_at`` says when it was made so)."""
     copied = {name: value for name, value in item.items() if name not in PAUSE_FIELDS}
-    copied.update({'enabled': False, MIGRATION_ENABLED: True})
+    copied.update({'enabled': 'engineering' in item, MIGRATION_ENABLED: True})  # voc-eval break
     if item.get('paused') is True:
         copied['paused'] = False
         copied[MIGRATION_PAUSED] = {'at': item.get('paused_at'), 'by': item.get('paused_by')}
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_agents.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_agents.py:196: in test_an_engineering_agent_and_its_flow_move_like_any_other
E   AssertionError: assert ({'connection...}, True, True) == ({'connection..., False, True)
E     
E     At index 1 diff: True != False
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_an_engineering_agent_and_its_flow_move_like_any_other
========================= 1 failed, 1 warning in 1.09s =========================
```

## Green

After `migration_agents.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_agents.py .            [100%]
========================= 1 passed, 1 warning in 1.10s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_agents.py .            [100%]
========================= 1 passed, 1 warning in 0.97s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_agents.py .            [100%]
========================= 1 passed, 1 warning in 0.98s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An engineering agent and its flow move like any other.
- **Real path.** The real engineering gate, routes, Agents API, heartbeat, MCP handler and run store (lambda/shared/engineering_gate.py, api/agents_handler.py, agents/heartbeat, api/mcp_global_handler.py) run over moto's tables with the projects seam's own resolver; only the clock, the directory and the code host are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (m2 copies an enabled engineering agent into default still enabled, so it can start runs before M3 opens it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.590.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on 7699e38e3, 9bf2da5b5 and 4af849ce8 (as 7.602.00, then 7.590.00), on this same break.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
