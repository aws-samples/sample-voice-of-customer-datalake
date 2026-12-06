---
item: 7.405.00
test: voc-datalake/lambda/briefing/test/test_dispatch_recorded.py::test_a_failing_tick_ends_its_row_and_fails
digest: 12b78b26162b594508ad8d1a6598fd5e31c35483fcf157bb12ac9e29ac098651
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/briefing/test/test_dispatch_recorded.py::test_a_failing_tick_ends_its_row_and_fails
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 16's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 43aa2230c.

## Break

A run that raises is never ended: its row counts until its end time.

```diff
diff --git a/voc-datalake/lambda/shared/scheduled_runs.py b/voc-datalake/lambda/shared/scheduled_runs.py
--- a/voc-datalake/lambda/shared/scheduled_runs.py
+++ b/voc-datalake/lambda/shared/scheduled_runs.py
@@ -77,7 +77,9 @@
     aggregates.put_item(Item={**row, 'ttl': int(ends_by.timestamp()) + TTL_MARGIN_SECONDS})
     try:
         yield
-    finally:
+    except Exception:
+        raise
+    else:
         ended = clock()
         try:
             aggregates.put_item(Item={**row, 'ended_at': ended.isoformat(),
```

## Red

```
collected 1 item
voc-datalake/lambda/briefing/test/test_dispatch_recorded.py F            [100%]
voc-datalake/lambda/briefing/test/test_dispatch_recorded.py:79: in test_a_failing_tick_ends_its_row_and_fails
E   AssertionError: assert [('briefing_d...ed-1', False)] == [('briefing_d...led-1', True)]
E     
E     At index 0 diff: ('briefing_dispatch#req-scheduled-1', False) != ('briefing_dispatch#req-scheduled-1', True)
E     Use -v to get more diff
FAILED voc-datalake/lambda/briefing/test/test_dispatch_recorded.py::test_a_failing_tick_ends_its_row_and_fails
========================= 1 failed, 1 warning in 0.29s =========================
```

## Green

After `scheduled_runs.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/briefing/test/test_dispatch_recorded.py .            [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

```
collected 1 item
voc-datalake/lambda/briefing/test/test_dispatch_recorded.py .            [100%]
========================= 1 passed, 1 warning in 0.25s =========================
```

```
collected 1 item
voc-datalake/lambda/briefing/test/test_dispatch_recorded.py .            [100%]
========================= 1 passed, 1 warning in 0.25s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A failing tick ends its row and fails.
- **Real path.** The real scheduled-run helper (`lambda/shared/scheduled_runs.py`) and the jobs that use it, against moto or the suite's table doubles; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a run that raises is never ended: its row counts until its end time), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/245 on voc-lead's train 16 as 7.405.00 (at 43aa2230c, tree 04d61e96), the first record of this test at its landing number: the Break, Red and Green above are this run's.
