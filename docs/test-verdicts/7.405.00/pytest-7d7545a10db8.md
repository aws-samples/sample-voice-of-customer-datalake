---
item: 7.405.00
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_recorded.py::test_the_tick_is_recorded_live_while_it_runs
digest: 39b5e45ef6cd4cfde8b121c555f08a55b418ff41691f240c7c84f219f5193cc6
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k/author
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

3h-M1 item 6, part 1: six scheduled jobs record their runs, so the migration can see one already under way when its freeze lands.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_recorded.py::test_the_tick_is_recorded_live_while_it_runs
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 16's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 43aa2230c.

## Break

The agents' heartbeat records and ends its row before the tick runs.

```diff
diff --git a/voc-datalake/lambda/agents/heartbeat/handler.py b/voc-datalake/lambda/agents/heartbeat/handler.py
--- a/voc-datalake/lambda/agents/heartbeat/handler.py
+++ b/voc-datalake/lambda/agents/heartbeat/handler.py
@@ -658,4 +658,5 @@
     # lands. Without ``AGGREGATES_TABLE`` the tick fails before it reads an agent.
     aggregates = _table(AGGREGATES_TABLE) if AGGREGATES_TABLE else None
     with recorded_run(aggregates, 'agent_heartbeat', context, datetime.now(UTC)):
-        return run_heartbeat(context)
+        pass
+    return run_heartbeat(context)
```

## Red

```
collected 1 item
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_recorded.py F   [100%]
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_recorded.py:40: in test_the_tick_is_recorded_live_while_it_runs
E   AssertionError: assert [[('agent_hea...ed-1', True)]] == [[('agent_hea...d-1', False)]]
E     
E     At index 0 diff: [('agent_heartbeat#req-scheduled-1', True)] != [('agent_heartbeat#req-scheduled-1', False)]
E     Use -v to get more diff
FAILED voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_recorded.py::test_the_tick_is_recorded_live_while_it_runs
========================= 1 failed, 1 warning in 0.56s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_recorded.py .   [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_recorded.py .   [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_recorded.py .   [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The tick is recorded live while it runs.
- **Real path.** The real scheduled-run helper (`lambda/shared/scheduled_runs.py`) and the jobs that use it, against moto or the suite's table doubles; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the agents' heartbeat records and ends its row before the tick runs), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/245 on voc-lead's train 16 as 7.405.00 (at 43aa2230c, tree 04d61e96), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.405.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
