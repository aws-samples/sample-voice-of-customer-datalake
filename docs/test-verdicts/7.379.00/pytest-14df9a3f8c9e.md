---
item: 7.379.00
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_freeze.py::test_while_frozen_the_tick_reads_no_agent_and_starts_none
digest: 43598102132dbdf4f9a3492416a539cf7d89c150468c41605a8dde5b0b95a38c
verdict: ACCEPT
evaluator: voc-eval/245
author: voc-mp-d/author
sha: 43aa2230c
tree: 04d61e96e75ad613745f44188aa8cc567cdd763e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The agents' heartbeat wakes no agent while the migration's freeze is set (3h-M3s-5, "The scheduled jobs" in quiescence): every agent it wakes is the deployment's (a workspace's agents run from 3g3-r…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_freeze.py::test_while_frozen_the_tick_reads_no_agent_and_starts_none
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 12's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c59e10e5c.

## Break

The tick wakes the agents while the freeze is set.

```diff
diff --git a/voc-datalake/lambda/agents/heartbeat/handler.py b/voc-datalake/lambda/agents/heartbeat/handler.py
--- a/voc-datalake/lambda/agents/heartbeat/handler.py
+++ b/voc-datalake/lambda/agents/heartbeat/handler.py
@@ -512,7 +512,7 @@
     if table is None or not store.state_machine_arn() or not FEEDBACK_TABLE or not AGGREGATES_TABLE:
         logger.warning('Agent heartbeat not configured; nothing to do')
         return {'evaluated': 0, 'started': 0, 'outcomes': {}}
-    if _deployment_frozen():
+    if False:
         logger.info("Agent heartbeat skipped: the migration's freeze is set")
         metrics.add_metric(name='AgentHeartbeatDeploymentFrozen', unit='Count', value=1)
         return {'evaluated': 0, 'started': 0, 'outcomes': {}, 'skipped': 'deployment_frozen'}
```

## Red

```
collected 1 item
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_freeze.py F     [100%]
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_freeze.py:41: in test_while_frozen_the_tick_reads_no_agent_and_starts_none
E   AssertionError: assert {'evaluated':...'started': 1}} == {'evaluated':...yment_frozen'}
E     
E     Differing items:
E     {'evaluated': 1} != {'evaluated': 0}
E     {'started': 1} != {'started': 0}
E     {'outcomes': {'started': 1}} != {'outcomes': {}}
E     Right contains 1 more item:
E     {'skipped': 'deployment_frozen'}
FAILED voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_freeze.py::test_while_frozen_the_tick_reads_no_agent_and_starts_none
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_freeze.py .     [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_freeze.py .     [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_freeze.py .     [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** While frozen the tick reads no agent and starts none.
- **Real path.** The real agents' heartbeat (`lambda/agents/heartbeat/handler.py`) with its tables and store as the suite wires them, and M1's schedules check; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the tick wakes the agents while the freeze is set), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/241 on voc-lead's train 12 as 7.379.00 (at c59e10e5c, tree d00f9abe), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c) as 7.379.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
