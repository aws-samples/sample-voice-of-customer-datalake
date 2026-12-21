---
item: 7.624.00
test: voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py::TestTheRunKeepsThemAndReadsTheFailedPageNext::test_the_pages_before_a_failed_one_are_queued_and_the_next_run_reads_it[a-throttle]
digest: 896d85f5c2a52abbca02b71f8e015635fdff2cb5b84cac3f845ad7f5371a3fa5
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py::TestTheRunKeepsThemAndReadsTheFailedPageNext::test_the_pages_before_a_failed_one_are_queued_and_the_next_run_reads_it[a-throttle]'
```



## Break

'{target.name}: page {page} fai' made 'voc-eval' (line 365).

```diff
diff --git a/voc-datalake/plugins/web_reviews/ingestor/handler.py b/voc-datalake/plugins/web_reviews/ingestor/handler.py
--- a/voc-datalake/plugins/web_reviews/ingestor/handler.py
+++ b/voc-datalake/plugins/web_reviews/ingestor/handler.py
@@ -362,7 +362,7 @@
             self._report(f'{target.name}: page {page} of a resumed read failed ({result.failure}); the next browser '
                          f'read tries it again ({resume_at.failed_runs} of {MAX_FAILED_RUNS} failed reads)')
         else:
-            self._report(f'{target.name}: page {page} failed ({result.failure}); the {len(result.reviews)} reviews '
+            self._report(f'voc-eval'
                          'before it are kept, and the next browser read starts at it')
 
     def _browse(self, tab: BrowserTab, target: WebTarget,
```

## Red

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py F [100%]
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py:161: in test_the_pages_before_a_failed_one_are_queued_and_the_next_run_reads_it
E   AssertionError: assert (['Page one.'...tarts at it']) == (['Page one.'...tarts at it'])
E     
E     At index 2 diff: ['voc-evalbefore it are kept, and the next browser read starts at it'] != ['Trustpilot: page 2 failed (BedrockThrottlingError); the 1 reviews before it are kept, and the next browser read starts at it']
E     Use -v to get more diff
FAILED voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py::TestTheRunKeepsThemAndReadsTheFailedPageNext::test_the_pages_before_a_failed_one_are_queued_and_the_next_run_reads_it[a-throttle]
========================= 1 failed, 1 warning in 0.36s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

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
========================= 1 passed, 1 warning in 0.23s =========================
```

## Reasons

- **Tests the item.** The pages before a failed one are queued and the next run reads it.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('{target.name}: page {page} fai' made 'voc-eval' (line 365)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's page-loss fix and parts 1-2 in web_reviews, the merged handler.py; voc-lead's split, 12-21 10:22) at d66fc1a34 with 7.624.00's working tree.
