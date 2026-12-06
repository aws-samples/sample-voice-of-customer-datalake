---
item: 7.405.00
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_recorded.py::test_the_tick_is_recorded_live_while_it_runs
digest: fa58d3c997a629cd793b2a446d922a7913da317bd1b48fa9e3b00431d7b99fbf
verdict: ACCEPT
evaluator: voc-eval/245
author: voc-mp-k/author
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
@@ -573,4 +573,5 @@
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
========================= 1 failed, 1 warning in 0.50s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_recorded.py .   [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_recorded.py .   [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_recorded.py .   [100%]
========================= 1 passed, 1 warning in 0.45s =========================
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
