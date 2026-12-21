---
item: 7.624.00
test: voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_unsent_watermarks.py::test_a_run_that_sends_its_reviews_moves_them_all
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_unsent_watermarks.py::test_a_run_that_sends_its_reviews_moves_them_all
```



## Break

'{target.watermark_prefix}_newe' made 'voc-eval' (line 331).

```diff
diff --git a/voc-datalake/plugins/web_reviews/ingestor/handler.py b/voc-datalake/plugins/web_reviews/ingestor/handler.py
--- a/voc-datalake/plugins/web_reviews/ingestor/handler.py
+++ b/voc-datalake/plugins/web_reviews/ingestor/handler.py
@@ -328,7 +328,7 @@
         newest = max((read.review.date for read in result.reviews if read.review.date), default=None)
         previous = self._watermark(target)
         if newest and (previous is None or newest > previous.isoformat()):
-            self.set_watermark(f'{target.watermark_prefix}_newest_review', newest)
+            self.set_watermark(f'voc-eval', newest)
         self.set_watermark(f'{target.watermark_prefix}_last_run', now_iso())
         metrics.add_metric(name='WebReviewsRead', unit='Count', value=len(result.reviews))
         logger.info(f'web_reviews {target.host}: {len(result.reviews)} reviews from {result.pages_read} pages '
```

## Red

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_unsent_watermarks.py F [100%]
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_unsent_watermarks.py:66: in test_a_run_that_sends_its_reviews_moves_them_all
E   AssertionError: assert {'newest_revi... marks': True} == {'newest_revi... marks': True}
E     
E     Omitting 3 identical items, use -vv to show
E     Differing items:
E     {'newest_review': False} != {'newest_review': True}
E     Use -v to get more diff
FAILED voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_unsent_watermarks.py::test_a_run_that_sends_its_reviews_moves_them_all
========================= 1 failed, 1 warning in 0.32s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_unsent_watermarks.py . [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_unsent_watermarks.py . [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_unsent_watermarks.py . [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

## Reasons

- **Tests the item.** A run that sends its reviews moves them all.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('{target.watermark_prefix}_newe' made 'voc-eval' (line 331)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's page-loss fix and parts 1-2 in web_reviews, the merged handler.py; voc-lead's split, 12-21 10:22) at d66fc1a34 with 7.624.00's working tree.
