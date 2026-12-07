---
item: 7.405.00
test: voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_an_ended_run_no_longer_counts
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_an_ended_run_no_longer_counts
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 16's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 43aa2230c.

## Break

live_runs counts an ended run as live.

```diff
diff --git a/voc-datalake/lambda/shared/scheduled_runs.py b/voc-datalake/lambda/shared/scheduled_runs.py
--- a/voc-datalake/lambda/shared/scheduled_runs.py
+++ b/voc-datalake/lambda/shared/scheduled_runs.py
@@ -115,6 +115,6 @@
         raise RowsExceeded(f'more than {max_rows} rows of {RUNS_PARTITION}')
     counted: dict[str, int] = {}
     for item in rows:
-        if 'ended_at' not in item and datetime.fromisoformat(str(item['ends_by'])) > now:
+        if datetime.fromisoformat(str(item['ends_by'])) > now:
             counted[str(item['job'])] = counted.get(str(item['job']), 0) + 1
     return counted
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py F                 [100%]
voc-datalake/lambda/shared/test/test_scheduled_runs.py:151: in test_an_ended_run_no_longer_counts
E   AssertionError: assert {'memory_scanner': 1} == {}
E     
E     Left contains 1 more item:
E     {'memory_scanner': 1}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_an_ended_run_no_longer_counts
========================= 1 failed, 1 warning in 0.49s =========================
```

## Green

After `scheduled_runs.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py .                 [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py .                 [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py .                 [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An ended run no longer counts.
- **Real path.** The real scheduled-run helper (`lambda/shared/scheduled_runs.py`) and the jobs that use it, against moto or the suite's table doubles; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (live_runs counts an ended run as live), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/245 on voc-lead's train 16 as 7.405.00 (at 43aa2230c, tree 04d61e96), the first record of this test at its landing number: the Break, Red and Green above are this run's.
