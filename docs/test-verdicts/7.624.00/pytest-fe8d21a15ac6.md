---
item: 7.624.00
test: voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py::TestTheCursorOfAFailedRead::test_the_last_failed_run_gives_the_place_up
digest: 30fd4fff69f969f997867834a744971947bb93a1ceb38973425381589b5f0584
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 24fc181d1
tree: b1fb598e0d0c92e11783e21b446a580cd7d4241f
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Two importer data-loss fixes: the web reviews ingestor keeps a later page's reviews when a page fails, and no ingestor's watermark moves before the reviews it covers are sent.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py::TestTheCursorOfAFailedRead::test_the_last_failed_run_gives_the_place_up
```



## Break

`>=` made `>` (line 89).

```diff
diff --git a/voc-datalake/plugins/web_reviews/ingestor/resume.py b/voc-datalake/plugins/web_reviews/ingestor/resume.py
--- a/voc-datalake/plugins/web_reviews/ingestor/resume.py
+++ b/voc-datalake/plugins/web_reviews/ingestor/resume.py
@@ -86,7 +86,7 @@
     failed_runs = 0
     if result.stop == 'failed' and cursor is not None and result.resume_page == cursor.page:
         failed_runs = cursor.failed_runs + 1
-        if failed_runs >= MAX_FAILED_RUNS:
+        if failed_runs > MAX_FAILED_RUNS:
             return None
     carried = cursor.reviews if cursor else 0
     return ResumeCursor(url=result.resume_url, page=result.resume_page, reviews=carried + len(result.reviews),
```

## Red

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py F [100%]
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py:304: in test_the_last_failed_run_gives_the_place_up
E   AssertionError: assert ResumeCursor(url='https://www.trustpilot.com/review/example.com?page=2', page=1, reviews=3, failed_runs=3) is None
E    +  where ResumeCursor(url='https://www.trustpilot.com/review/example.com?page=2', page=1, reviews=3, failed_runs=3) = next_cursor(ResumeCursor(url='https://www.trustpilot.com/review/example.com?page=2', page=1, reviews=3, failed_runs=2), TargetResult(reviews=[], pages_read=1, blocked=None, off_host=False, error_page=False, extracted=0, title='', declares....trustpilot.com/review/example.com?p
E    +    where ResumeCursor(url='https://www.trustpilot.com/review/example.com?page=2', page=1, reviews=3, failed_runs=2) = ResumeCursor('https://www.trustpilot.com/review/example.com?page=2', 1, 3, (3 - 1))
E    +    and   TargetResult(reviews=[], pages_read=1, blocked=None, off_host=False, error_page=False, extracted=0, title='', declares....trustpilot.com/review/example.com?page=2', resume_page=1, failure='PageLoadError', taken_pages=[], session_lost=False) = failed(1)
E    +      where failed = <test_web_reviews_page_failure.TestTheCursorOfAFailedRead object at 0xfacb779984d0>.failed
FAILED voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py::TestTheCursorOfAFailedRead::test_the_last_failed_run_gives_the_place_up
========================= 1 failed, 1 warning in 0.27s =========================
```

## Green

After `resume.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py . [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py . [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py . [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

## Reasons

- **Tests the item.** The last failed run gives the place up.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`>=` made `>` (line 89)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's page-loss fix and parts 1-2 in web_reviews, the merged handler.py; voc-lead's split, 12-21 10:22) at d66fc1a34 with 7.624.00's working tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.624.00 (at 24fc181d1, tree b1fb598e): train 7.624.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
