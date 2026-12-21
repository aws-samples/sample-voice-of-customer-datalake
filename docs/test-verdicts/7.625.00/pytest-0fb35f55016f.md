---
item: 7.625.00
test: voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py::test_a_failed_page_after_lost_reads_counts_a_failed_one_and_keeps_the_lost
digest: 3745d9313fce7f4348f6d9ec31e8a252b50ab6c4306c47d484ea0068548a6819
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 956c28fc7
tree: 8e1f81c183e76440024dc8e7201293b674185a81
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The agents read the model check too: a plan step and an engineering run start only on a model the deployment can call, falling within its family to one that passes, and are refused in the check's wor…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py::test_a_failed_page_after_lost_reads_counts_a_failed_one_and_keeps_the_lost
```



## Break

A resumed read's earlier lost reads are not carried: each read starts the lost count again.

```diff
diff --git a/voc-datalake/plugins/web_reviews/ingestor/resume.py b/voc-datalake/plugins/web_reviews/ingestor/resume.py
--- a/voc-datalake/plugins/web_reviews/ingestor/resume.py
+++ b/voc-datalake/plugins/web_reviews/ingestor/resume.py
@@ -96,7 +96,7 @@
         return None
     failed_runs = lost_runs = 0
     if result.stop == 'failed' and cursor is not None and result.resume_page == cursor.page:
-        failed_runs, lost_runs = cursor.failed_runs, cursor.lost_runs
+        failed_runs, lost_runs = cursor.failed_runs, 0
         if result.session_lost:
             lost_runs += 1
         else:
```

## Red

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py F [100%]
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py:42: in test_a_failed_page_after_lost_reads_counts_a_failed_one_and_keeps_the_lost
E   AssertionError: assert ResumeCursor(..., lost_runs=0) == ResumeCursor(..., lost_runs=2)
E     
E     Omitting 4 identical items, use -vv to show
E     Differing attributes:
E     ['lost_runs']
E     
E     Drill down into differing attribute lost_runs:
E       lost_runs: 0 != 2
FAILED voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py::test_a_failed_page_after_lost_reads_counts_a_failed_one_and_keeps_the_lost
========================= 1 failed, 1 warning in 0.27s =========================
```

## Green

After `resume.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py . [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py . [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py . [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

## Reasons

- **Tests the item.** A failed page after lost reads counts a failed one and keeps the lost.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a resumed read's earlier lost reads are not carried: each read starts the lost count again), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.625.00's (voc-mp-d's gaps part B, a lost browser read; voc-lead 12-21 15:31) at 956c28fc7 with 7.625.00's working tree.
