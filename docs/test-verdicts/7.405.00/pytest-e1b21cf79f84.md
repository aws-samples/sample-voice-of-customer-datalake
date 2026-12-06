---
item: 7.405.00
test: voc-datalake/lambda/memory/test/test_workers_recorded.py::test_the_sweep_is_recorded_live_while_it_runs_and_ended_after
digest: 30e2cbbf75889abd02bf35983363332113dc949c82daa2d1558946fc1db7ce0b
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/memory/test/test_workers_recorded.py::test_the_sweep_is_recorded_live_while_it_runs_and_ended_after
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 16's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 43aa2230c.

## Break

Memory retention records and ends its row before it sweeps.

```diff
diff --git a/voc-datalake/lambda/memory/retention/handler.py b/voc-datalake/lambda/memory/retention/handler.py
--- a/voc-datalake/lambda/memory/retention/handler.py
+++ b/voc-datalake/lambda/memory/retention/handler.py
@@ -166,8 +166,9 @@
     # (shared/scheduled_runs.py): so the migration sees a sweep already under way when its freeze lands. Without
     # ``AGGREGATES_TABLE`` the sweep fails before it reads a memory.
     with recorded_run(_table(AGGREGATES_TABLE) if AGGREGATES_TABLE else None, 'memory_retention', context, now):
-        result = sweep(table, now, context.get_remaining_time_in_millis, workspaces=workspaces,
-                       frozen=lambda: _deployment_frozen(workspaces_name))
+        pass
+    result = sweep(table, now, context.get_remaining_time_in_millis, workspaces=workspaces,
+                   frozen=lambda: _deployment_frozen(workspaces_name))
     total = result['expired'] + result['decayed']
     if total:
         metrics.add_metric(name='MemoriesArchived', unit=MetricUnit.Count, value=total)
```

## Red

```
collected 1 item
voc-datalake/lambda/memory/test/test_workers_recorded.py F               [100%]
voc-datalake/lambda/memory/test/test_workers_recorded.py:87: in test_the_sweep_is_recorded_live_while_it_runs_and_ended_after
E   AssertionError: assert ([[('memory_r...ed-1', True)]) == ([[('memory_r...ed-1', True)])
E     
E     At index 0 diff: [[('memory_retention#req-scheduled-1', True)]] != [[('memory_retention#req-scheduled-1', False)]]
E     Use -v to get more diff
FAILED voc-datalake/lambda/memory/test/test_workers_recorded.py::test_the_sweep_is_recorded_live_while_it_runs_and_ended_after
========================= 1 failed, 1 warning in 0.28s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/memory/test/test_workers_recorded.py .               [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

```
collected 1 item
voc-datalake/lambda/memory/test/test_workers_recorded.py .               [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

```
collected 1 item
voc-datalake/lambda/memory/test/test_workers_recorded.py .               [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The sweep is recorded live while it runs and ended after.
- **Real path.** The real scheduled-run helper (`lambda/shared/scheduled_runs.py`) and the jobs that use it, against moto or the suite's table doubles; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (memory retention records and ends its row before it sweeps), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/245 on voc-lead's train 16 as 7.405.00 (at 43aa2230c, tree 04d61e96), the first record of this test at its landing number: the Break, Red and Green above are this run's.
