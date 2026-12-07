---
item: 7.405.00
test: voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_a_failed_first_put_raises_and_the_run_never_starts
digest: 66bb9f3723d0cdcedd1c5923f8381aa40c59cc2515b1dac14047455018030e77
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k/author
sha: f260f3b6c
tree: cca153431ac931ec58d47cdef2107e3df106acd8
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_a_failed_first_put_raises_and_the_run_never_starts
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 16's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 43aa2230c.

## Break

A failed first put is ignored and the run goes on unseen.

```diff
diff --git a/voc-datalake/lambda/shared/scheduled_runs.py b/voc-datalake/lambda/shared/scheduled_runs.py
--- a/voc-datalake/lambda/shared/scheduled_runs.py
+++ b/voc-datalake/lambda/shared/scheduled_runs.py
@@ -78,7 +78,10 @@
     if job not in RECORDED_JOBS:
         raise ValueError(f'{job!r} is not a recorded job (shared/scheduled_runs.py RECORDED_JOBS)')
     row = {**run_key(job, run_id, nonce()), 'job': job, 'started_at': now.isoformat(), 'ends_by': ends_by.isoformat()}
-    aggregates.put_item(Item={**row, 'ttl': int(ends_by.timestamp()) + TTL_MARGIN_SECONDS})
+    try:
+        aggregates.put_item(Item={**row, 'ttl': int(ends_by.timestamp()) + TTL_MARGIN_SECONDS})
+    except (ClientError, BotoCoreError):
+        pass
     try:
         yield
     finally:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py F                 [100%]
voc-datalake/lambda/shared/test/test_scheduled_runs.py:106: in test_a_failed_first_put_raises_and_the_run_never_starts
E   Failed: DID NOT RAISE ClientError
FAILED voc-datalake/lambda/shared/test/test_scheduled_runs.py::test_a_failed_first_put_raises_and_the_run_never_starts
========================= 1 failed, 1 warning in 0.56s =========================
```

## Green

After `scheduled_runs.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py .                 [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py .                 [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_scheduled_runs.py .                 [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A failed first put raises and the run never starts.
- **Real path.** The real scheduled-run helper (`lambda/shared/scheduled_runs.py`) and the jobs that use it, against moto or the suite's table doubles; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a failed first put is ignored and the run goes on unseen), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/245 on voc-lead's train 16 as 7.405.00 (at 43aa2230c, tree 04d61e96), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.405.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.405.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
