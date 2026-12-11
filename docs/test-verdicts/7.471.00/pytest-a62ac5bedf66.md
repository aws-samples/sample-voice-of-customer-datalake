---
item: 7.471.00
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestATickWithoutTheSetting::test_is_the_deployment_s_alone_and_never_reads_a_workspace
digest: 3252378a5102e46d65e1954e6a217dbf3c9a89805d16f5228553daeb1192507b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-l/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
@@ -525,6 +525,7 @@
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
collected 1 item
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py F  [100%]
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py:134: in test_is_the_deployment_s_alone_and_never_reads_a_workspace
E   AssertionError: Expected 'is_current_member' to not have been called. Called 1 times.
E   Calls: [call('ws_00000000000000000000000000', 'sub-owner')].
FAILED voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestATickWithoutTheSetting::test_is_the_deployment_s_alone_and_never_reads_a_workspace
========================= 1 failed, 1 warning in 0.52s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py .  [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py .  [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py .  [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_is_the_deployment_s_alone_and_never_reads_a_workspace`: as its name says. Real path: the agents' heartbeat's own tick (agents/heartbeat/handler.py) over moto's tables, the membership read a stand-in where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.471.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
