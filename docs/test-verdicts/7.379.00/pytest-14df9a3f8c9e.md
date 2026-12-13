---
item: 7.379.00
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_freeze.py::test_while_frozen_the_tick_reads_no_agent_and_starts_none
digest: 8d969ddd37061050b9af4ab26d0ea00eb1d8d7f362dfad1f8c8f09e575dd0f23
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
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

The agents' heartbeat wakes no agent while the migration's freeze is set (3h-M3s-5, "The scheduled jobs" in quiescence): every agent it wakes is the deployment's (a workspace's agents run from 3g3-r…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_freeze.py::test_while_frozen_the_tick_reads_no_agent_and_starts_none
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 12's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c59e10e5c.

## Break

The tick wakes the agents while the freeze is set. (Refitted at train 57, 7.581.00, to the code as route-split slice C1 left it: the same break of the same rule; the skip is now two branches on `closed` (frozen returns early, moved skips only the deployment's pass), so `if False:` on the first would still skip via the second; reading the freeze as open is the same bug, the tick waking agents while frozen.)

```diff
--- a/voc-datalake/lambda/agents/heartbeat/handler.py
+++ b/voc-datalake/lambda/agents/heartbeat/handler.py
@@ -615,1 +615,1 @@
-    closed = _deployment_frozen()
+    closed = _deployment_frozen() and None  # voc-eval2 break
```

## Red

```
__________ test_while_frozen_the_tick_reads_no_agent_and_starts_none ___________
<scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_freeze.py:48: in test_while_frozen_the_tick_reads_no_agent_and_starts_none
    assert hb.run_heartbeat(_context(), now=NOW) == FROZEN
E   AssertionError: assert {'evaluated':...'started': 1}} == {'evaluated':...yment_frozen'}
E     
E     Differing items:
E     {'started': 1} != {'started': 0}
E     {'outcomes': {'started': 1}} != {'outcomes': {}}
E     {'evaluated': 1} != {'evaluated': 0}
E     Right contains 1 more item:
E     {'skipped': 'deployment_frozen'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_freeze.py::test_while_frozen_the_tick_reads_no_agent_and_starts_none
============================== 1 failed in 0.59s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_freeze.py::test_while_frozen_the_tick_reads_no_agent_and_starts_none
============================== 1 passed in 0.55s ===============================
```

```
============================== 1 passed in 0.36s ===============================
```

```
============================== 1 passed in 0.36s ===============================
```

## Reasons

- **Tests the item.** While frozen the tick reads no agent and starts none.
- **Real path.** The real agents' heartbeat (`lambda/agents/heartbeat/handler.py`) with its tables and store as the suite wires them, and M1's schedules check; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the tick wakes the agents while the freeze is set), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/241 on voc-lead's train 12 as 7.379.00 (at c59e10e5c, tree d00f9abe), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c) as 7.379.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 28 (at f8fa1920e) as 7.379.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 29's frozen sha (e1b8b3850) with voc-lead's landing fix staged (tree 43c81783), taken for voc-eval (the Mac's 16:06 split, voc-eval's t29_part2.json): the entry moved with the train's edits to the files its test reads; the verdict's own Break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 at 0ed0a38e1 as 7.379.00, taken for voc-eval3/1 (voc-lead's 03:56, which gave voc-eval2 the entries C1's files move): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
