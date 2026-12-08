---
item: 7.405.00
test: voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_a_run_is_recorded_live_while_it_runs
digest: cd9877911d4677a538b847ccd780772ad3b7a8e6f7f57c524b9661779c6c8020
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k/author
sha: 296ec03c9
tree: 61b26226a97ab64bf130423aa71082431de16b50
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_a_run_is_recorded_live_while_it_runs
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 16's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 43aa2230c.

## Break

A run's row names its end time as its start.

```diff
diff --git a/voc-datalake/lambda/shared/scheduled_runs.py b/voc-datalake/lambda/shared/scheduled_runs.py
--- a/voc-datalake/lambda/shared/scheduled_runs.py
+++ b/voc-datalake/lambda/shared/scheduled_runs.py
@@ -77,7 +77,7 @@
     invocations are two rows; ``clock`` tells the end's time."""
     if job not in RECORDED_JOBS:
         raise ValueError(f'{job!r} is not a recorded job (shared/scheduled_runs.py RECORDED_JOBS)')
-    row = {**run_key(job, run_id, nonce()), 'job': job, 'started_at': now.isoformat(), 'ends_by': ends_by.isoformat()}
+    row = {**run_key(job, run_id, nonce()), 'job': job, 'started_at': ends_by.isoformat(), 'ends_by': ends_by.isoformat()}
     aggregates.put_item(Item={**row, 'ttl': int(ends_by.timestamp()) + TTL_MARGIN_SECONDS})
     try:
         yield
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py F                 [100%]
voc-datalake/lambda/shared/test/test_scheduled_runs.py:50: in test_a_run_is_recorded_live_while_it_runs
E   AssertionError: assert [('memory_sca...0:00', False)] == [('memory_sca...0:00', False)]
E     
E     At index 0 diff: ('memory_scanner#req-1#n1', 'memory_scanner', '2026-12-06T14:15:00+00:00', '2026-12-06T14:15:00+00:00', False) != ('memory_scanner#req-1#n1', 'memory_scanner', '2026-12-06T14:00:00+00:00', '2026-12-06T14:15:00+00:00', False)
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_a_run_is_recorded_live_while_it_runs
========================= 1 failed, 1 warning in 0.86s =========================
```

## Green

After `scheduled_runs.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py .                 [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py .                 [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py .                 [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A run is recorded live while it runs.
- **Real path.** The real scheduled-run helper (`lambda/shared/scheduled_runs.py`) and the jobs that use it, against moto or the suite's table doubles; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a run's row names its end time as its start), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/245 on voc-lead's train 16 as 7.405.00 (at 43aa2230c, tree 04d61e96), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.405.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.405.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.405.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
