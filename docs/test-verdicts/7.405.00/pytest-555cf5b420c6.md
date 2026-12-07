---
item: 7.405.00
test: voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_the_row_is_ended_when_the_run_raises
digest: 66ed73a5a401b84f85bd015bc424623ac6cea43dc4585bf498616236fc84555d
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_the_row_is_ended_when_the_run_raises
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 16's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 43aa2230c.

## Break

A run's end is recorded at its start time, not when it ended.

```diff
diff --git a/voc-datalake/lambda/shared/scheduled_runs.py b/voc-datalake/lambda/shared/scheduled_runs.py
--- a/voc-datalake/lambda/shared/scheduled_runs.py
+++ b/voc-datalake/lambda/shared/scheduled_runs.py
@@ -78,7 +78,7 @@
     try:
         yield
     finally:
-        ended = clock()
+        ended = now
         try:
             aggregates.put_item(Item={**row, 'ended_at': ended.isoformat(),
                                       'ttl': int(ended.timestamp()) + ENDED_TTL_SECONDS})
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py F                 [100%]
voc-datalake/lambda/shared/test/test_scheduled_runs.py:97: in test_the_row_is_ended_when_the_run_raises
E   AssertionError: assert ['2026-12-06T14:00:00+00:00'] == ['2026-12-06T14:02:00+00:00']
E     
E     At index 0 diff: '2026-12-06T14:00:00+00:00' != '2026-12-06T14:02:00+00:00'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_the_row_is_ended_when_the_run_raises
========================= 1 failed, 1 warning in 0.50s =========================
```

## Green

After `scheduled_runs.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py .                 [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py .                 [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py .                 [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The row is ended when the run raises.
- **Real path.** The real scheduled-run helper (`lambda/shared/scheduled_runs.py`) and the jobs that use it, against moto or the suite's table doubles; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a run's end is recorded at its start time, not when it ended), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/245 on voc-lead's train 16 as 7.405.00 (at 43aa2230c, tree 04d61e96), the first record of this test at its landing number: the Break, Red and Green above are this run's.
