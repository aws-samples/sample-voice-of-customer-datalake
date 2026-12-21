---
item: 7.625.00
test: voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py::test_a_lost_read_at_its_own_page_counts_a_lost_read_not_a_failed_one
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py::test_a_lost_read_at_its_own_page_counts_a_lost_read_not_a_failed_one
```



## Break

A resumed read that lost the browser at its own page counts a failed run, not a lost read.

```diff
diff --git a/voc-datalake/plugins/web_reviews/ingestor/resume.py b/voc-datalake/plugins/web_reviews/ingestor/resume.py
--- a/voc-datalake/plugins/web_reviews/ingestor/resume.py
+++ b/voc-datalake/plugins/web_reviews/ingestor/resume.py
@@ -98,7 +98,7 @@
     if result.stop == 'failed' and cursor is not None and result.resume_page == cursor.page:
         failed_runs, lost_runs = cursor.failed_runs, cursor.lost_runs
         if result.session_lost:
-            lost_runs += 1
+            failed_runs += 1
         else:
             failed_runs += 1
         if failed_runs >= MAX_FAILED_RUNS or lost_runs >= MAX_LOST_RUNS:
```

## Red

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py F [100%]
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py:31: in test_a_lost_read_at_its_own_page_counts_a_lost_read_not_a_failed_one
E   AssertionError: assert None == ResumeCursor(url='https://www.trustpilot.com/review/example.com?page=2', page=1, reviews=4, failed_runs=2, lost_runs=1)
E    +  where None = next_cursor(ResumeCursor(url='https://www.trustpilot.com/review/example.com?page=2', page=1, reviews=3, failed_runs=2, lost_runs=0), TargetResult(reviews=[ReadReview(review=ExtractedReview(text='a', rating=None, date='2026-10-01', title=None, author=N...ot.com/review/example.com?page=2', resume_page=1, failure='BrowserConnectionClosed', taken_pages=[], session_lost=True), targ
E    +    where TargetResult(reviews=[ReadReview(review=ExtractedReview(text='a', rating=None, date='2026-10-01', title=None, author=N...ot.com/review/example.com?page=2', resume_page=1, failure='BrowserConnectionClosed', taken_pages=[], session_lost=True) = stopped_at_page_2(lost=True)
E    +  and   ResumeCursor(url='https://www.trustpilot.com/review/example.com?page=2', page=1, reviews=4, failed_runs=2, lost_runs=1) = ResumeCursor('https://www.trustpilot.com/review/example.com?page=2', 1, 4, (3 - 1), 1)
FAILED voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py::test_a_lost_read_at_its_own_page_counts_a_lost_read_not_a_failed_one
========================= 1 failed, 1 warning in 0.30s =========================
```

## Green

After `resume.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py . [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py . [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_session_lost.py . [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

## Reasons

- **Tests the item.** A lost read at its own page counts a lost read not a failed one.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a resumed read that lost the browser at its own page counts a failed run, not a lost read), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.625.00's (voc-mp-d's gaps part B, a lost browser read; voc-lead 12-21 15:31) at 956c28fc7 with 7.625.00's working tree.
