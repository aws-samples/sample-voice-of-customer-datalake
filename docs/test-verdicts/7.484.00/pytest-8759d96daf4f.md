---
item: 7.484.00
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestATickWithTheEngineeringScopeSet::test_an_engineering_agent_in_the_workspace_is_skipped_named_and_never_started
digest: 03aaee075d9e914c178798b64ff7bb1b9439f9d922f23638a610816309c806f1
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-l/author
sha: 0ed0a38e1
tree: 11802946e7cd315e53cf9590c7c39af2622ad15f
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-r2d: the six follow-ups the carries of 7.470.00 to 7.472.00 (3g3-r2a, r2b and r2c) deferred to their author.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestATickWithTheEngineeringScopeSet::test_an_engineering_agent_in_the_workspace_is_skipped_named_and_never_started
```

## Break

In `voc-datalake/lambda/agents/heartbeat/handler.py`, `if workspace is not None and store.is_engineering_agent(agent):` became `if False:  # voc-eval3 break`. In my scratch tree at train 32's frozen sha (07e3d7e4e, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/agents/heartbeat/handler.py b/voc-datalake/lambda/agents/heartbeat/handler.py
--- a/voc-datalake/lambda/agents/heartbeat/handler.py
+++ b/voc-datalake/lambda/agents/heartbeat/handler.py
@@ -481,7 +481,7 @@
 def process_agent(table: Any, agent: Mapping[str, Any], ctx: Context) -> str:
     """One agent's tick, in the pass's scope (``ctx.workspace``); the outcome (``started`` or a skip reason)."""
     workspace = ctx.workspace
-    if workspace is not None and store.is_engineering_agent(agent):
+    if False:  # voc-eval3 break
         # (3g3-r2d) the engineering agents are the deployment's (their runs start on its keys, shared/
         # engineering_agent_runs.py): one in the run scope's workspace is never healed, woken or started there.
         return store.record_skip(table, agent, ENGINEERING_NOT_IN_WORKSPACE, workspace=workspace)
```

## Red

```
E   AssertionError: assert {'not_due': 1} == {'engineering...workspace': 1}
E     
E     Left contains 1 more item:
E     {'not_due': 1}
E     Right contains 1 more item:
E     {'engineering_not_in_workspace': 1}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestATickWithTheEngineeringScopeSet::test_an_engineering_agent_in_the_workspace_is_skipped_named_and_never_started
============================== 1 failed in 0.53s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestATickWithTheEngineeringScopeSet::test_an_engineering_agent_in_the_workspace_is_skipped_named_and_never_started
============================== 1 passed in 0.51s ===============================
```

```
============================== 1 passed in 0.49s ===============================
```

```
============================== 1 passed in 0.49s ===============================
```

## Reasons

3g3-r2d: the engineering agents are the deployment's; one found in default's workspace is skipped there, named, its engineering flow never readied or started. Real path: the Agents API through its handler (api/agents_handler.py) and the heartbeat's own tick (agents/heartbeat/handler.py) over moto's tables, the membership read through the workspace's own store; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helper's patch over 2565b54ca (voc-eval3's 00:0x (12-09) line in voc-lead.md), its breaks run again here; judged as a fix: red with the fix reverted.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 11802946 at 0ed0a38e1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 0ed0a38e1 as 7.484.00, taken for voc-eval3/1 (voc-lead's 03:56, which gave voc-eval2 the entries C1's files move): a later carry edited this test's file or its chain, which moved its digest.
