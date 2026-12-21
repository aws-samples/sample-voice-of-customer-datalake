---
item: 7.624.00
test: voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_unsent_watermarks.py::test_a_failed_send_moves_none_of_the_targets_watermarks_and_the_next_run_reads_its_reviews_again
digest: fec44ace9d7badba2c280de9d6189e4074eb7f1f1387cd67a46ed36ebfe13237
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: d66fc1a34
tree: 25887c961b6240a9060217009c6c052f3427e417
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_unsent_watermarks.py::test_a_failed_send_moves_none_of_the_targets_watermarks_and_the_next_run_reads_its_reviews_again
```



## Break

0 made 1 (line 91).

```diff
diff --git a/voc-datalake/plugins/web_reviews/ingestor/resume.py b/voc-datalake/plugins/web_reviews/ingestor/resume.py
--- a/voc-datalake/plugins/web_reviews/ingestor/resume.py
+++ b/voc-datalake/plugins/web_reviews/ingestor/resume.py
@@ -88,7 +88,7 @@
         failed_runs = cursor.failed_runs + 1
         if failed_runs >= MAX_FAILED_RUNS:
             return None
-    carried = cursor.reviews if cursor else 0
+    carried = cursor.reviews if cursor else 1
     return ResumeCursor(url=result.resume_url, page=result.resume_page, reviews=carried + len(result.reviews),
                         failed_runs=failed_runs)
```

## Red

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_unsent_watermarks.py F [100%]
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_unsent_watermarks.py:59: in test_a_failed_send_moves_none_of_the_targets_watermarks_and_the_next_run_reads_its_reviews_again
E   AssertionError: assert (['p1 a', 'p1...'reviews': 5}) == (['p1 a', 'p1...'reviews': 4})
E     
E     At index 2 diff: {'url': 'https://www.trustpilot.com/review/example.com?page=3', 'page': 2, 'reviews': 5} != {'url': 'https://www.trustpilot.com/review/example.com?page=3', 'page': 2, 'reviews': 4}
E     Use -v to get more diff
FAILED voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_unsent_watermarks.py::test_a_failed_send_moves_none_of_the_targets_watermarks_and_the_next_run_reads_its_reviews_again
========================= 1 failed, 1 warning in 0.31s =========================
```

## Green

After `resume.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_unsent_watermarks.py . [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_unsent_watermarks.py . [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_unsent_watermarks.py . [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

## Reasons

- **Tests the item.** A failed send moves none of the targets watermarks and the next run reads its reviews again.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (0 made 1 (line 91)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's page-loss fix and parts 1-2 in web_reviews, the merged handler.py; voc-lead's split, 12-21 10:22) at d66fc1a34 with 7.624.00's working tree.
