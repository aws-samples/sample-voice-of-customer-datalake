---
item: 7.624.00
test: voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py::TestTheReaderKeepsThePagesBeforeAFailedOne::test_a_later_page_that_fails_stops_the_read_there_keeping_the_pages_before_it[a-throttle]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py::TestTheReaderKeepsThePagesBeforeAFailedOne::test_a_later_page_that_fails_stops_the_read_there_keeping_the_pages_before_it[a-throttle]'
```



## Break

0 made 1 (line 112).

```diff
diff --git a/voc-datalake/plugins/web_reviews/ingestor/target_reader.py b/voc-datalake/plugins/web_reviews/ingestor/target_reader.py
--- a/voc-datalake/plugins/web_reviews/ingestor/target_reader.py
+++ b/voc-datalake/plugins/web_reviews/ingestor/target_reader.py
@@ -109,7 +109,7 @@
     #: Whether a review is new enough to send (the target's watermark).
     is_new: Callable[[ExtractedReview], bool]
     #: Pages already read by the backfill this read resumes (0 for a fresh read, and for a cursor at the first page).
-    start_page: int = 0
+    start_page: int = 1
     #: Whether this read resumes a stored cursor (its own first page that fails is then a ``failed`` stop).
     resumed: bool = False
     #: Whether a page without a new review ends the read (False while backfilling).
```

## Red

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py F [100%]
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py:113: in test_a_later_page_that_fails_stops_the_read_there_keeping_the_pages_before_it
E   AssertionError: assert (['on https:/...ottlingError') == (['on https:/...ottlingError')
E     
E     At index 3 diff: 2 != 1
E     Use -v to get more diff
FAILED voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py::TestTheReaderKeepsThePagesBeforeAFailedOne::test_a_later_page_that_fails_stops_the_read_there_keeping_the_pages_before_it[a-throttle]
========================= 1 failed, 1 warning in 0.36s =========================
```

## Green

After `target_reader.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py . [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py . [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py . [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

## Reasons

- **Tests the item.** A later page that fails stops the read there keeping the pages before it.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (0 made 1 (line 112)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's page-loss fix and parts 1-2 in web_reviews, the merged handler.py; voc-lead's split, 12-21 10:22) at d66fc1a34 with 7.624.00's working tree.
