---
item: 7.471.00
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestATickWithoutTheSetting::test_is_the_deployment_s_alone_and_never_reads_a_workspace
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

3g3-r2b: the agents' heartbeat wakes default's agents in default's workspace (on 7.470.00, r2a).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestATickWithoutTheSetting::test_is_the_deployment_s_alone_and_never_reads_a_workspace
```

## Break

In `voc-datalake/lambda/agents/heartbeat/handler.py`, `(nothing)` became `is_current_member('ws_00000000000000000000000000', str(agent.get('owner_sub')))  # voc-eval3 break`. In my scratch tree at train 29's frozen sha (e1b8b3850, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/agents/heartbeat/handler.py b/voc-datalake/lambda/agents/heartbeat/handler.py
--- a/voc-datalake/lambda/agents/heartbeat/handler.py
+++ b/voc-datalake/lambda/agents/heartbeat/handler.py
@@ -532,6 +532,7 @@
     workspace's current members (shared/request_workspace.py ``is_current_member``, strongly consistent); None for the
     deployment's agents, as before."""
     if workspace is None:
+        is_current_member('ws_00000000000000000000000000', str(agent.get('owner_sub')))  # voc-eval3 break
         return None
     owner = agent.get('owner_sub')
     return None if isinstance(owner, str) and owner and is_current_member(workspace.ws, owner) else OWNER_NOT_A_MEMBER
```

## Red

```
E   AssertionError: Expected 'is_current_member' to not have been called. Called 1 times.
E   Calls: [call('ws_00000000000000000000000000', 'sub-owner')].
FAILED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestATickWithoutTheSetting::test_is_the_deployment_s_alone_and_never_reads_a_workspace
============================== 1 failed in 0.54s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestATickWithoutTheSetting::test_is_the_deployment_s_alone_and_never_reads_a_workspace
============================== 1 passed in 0.51s ===============================
```

```
============================== 1 passed in 0.50s ===============================
```

```
============================== 1 passed in 0.57s ===============================
```

## Reasons

`test_is_the_deployment_s_alone_and_never_reads_a_workspace`: as its name says. Real path: the agents' heartbeat's own tick (agents/heartbeat/handler.py) over moto's tables, the membership read a stand-in where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.471.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 11802946 at 0ed0a38e1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 0ed0a38e1 as 7.471.00, taken for voc-eval/248 (voc-lead's 03:56, which gave voc-eval2 the entries C1's files move): a later carry edited this test's file or its chain, which moved its digest.
