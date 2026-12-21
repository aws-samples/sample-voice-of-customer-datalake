---
item: 7.624.00
test: voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py::TestTheRunKeepsThemAndReadsTheFailedPageNext::test_a_page_that_closes_the_browser_every_time_is_bounded_and_the_targets_after_it_are_read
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py::TestTheRunKeepsThemAndReadsTheFailedPageNext::test_a_page_that_closes_the_browser_every_time_is_bounded_and_the_targets_after_it_are_read
```



## Break

Returns None (line 283).

```diff
diff --git a/voc-datalake/plugins/web_reviews/ingestor/handler.py b/voc-datalake/plugins/web_reviews/ingestor/handler.py
--- a/voc-datalake/plugins/web_reviews/ingestor/handler.py
+++ b/voc-datalake/plugins/web_reviews/ingestor/handler.py
@@ -280,7 +280,7 @@
         def extract(snapshot: PageSnapshot) -> list[ExtractedReview]:
             if not backfill and cache.unchanged(snapshot):
                 notes.unchanged = True
-                return []  # nothing new on it, and no model call
+                return None  # voc-eval break
             return self._extract(snapshot)
         return extract
```

## Red

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py F [100%]
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py:188: in test_a_page_that_closes_the_browser_every_time_is_bounded_and_the_targets_after_it_are_read
E   AssertionError: assert ({}, ['Trustp...(TypeError)']) == ({}, ['Trustp... first page'])
E     
E     At index 1 diff: ['Trustpilot: page 2 of a resumed read failed 3 times in a row; its place is given up, and the next read starts at the first page', 'Other: failed (TypeError)'] != ['Trustpilot: page 2 of a resumed read failed 3 times in a row; its place is given up, and the next read starts at the first page']
E     Use -v to get more diff
FAILED voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py::TestTheRunKeepsThemAndReadsTheFailedPageNext::test_a_page_that_closes_the_browser_every_time_is_bounded_and_the_targets_after_it_are_read
========================= 1 failed, 1 warning in 0.28s =========================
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
========================= 1 passed, 1 warning in 0.24s =========================
```

## Reasons

- **Tests the item.** A page that closes the browser every time is bounded and the targets after it are read.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (returns None (line 283)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's page-loss fix and parts 1-2 in web_reviews, the merged handler.py; voc-lead's split, 12-21 10:22) at d66fc1a34 with 7.624.00's working tree.
