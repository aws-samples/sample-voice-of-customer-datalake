---
item: 7.624.00
test: voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py::TestTheRunKeepsThemAndReadsTheFailedPageNext::test_a_page_is_marked_read_only_once_its_reviews_are_queued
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py::TestTheRunKeepsThemAndReadsTheFailedPageNext::test_a_page_is_marked_read_only_once_its_reviews_are_queued
```



## Break

Returns None (line 127).

```diff
diff --git a/voc-datalake/plugins/web_reviews/ingestor/target_reader.py b/voc-datalake/plugins/web_reviews/ingestor/target_reader.py
--- a/voc-datalake/plugins/web_reviews/ingestor/target_reader.py
+++ b/voc-datalake/plugins/web_reviews/ingestor/target_reader.py
@@ -124,7 +124,7 @@
 
 
 def _review_key(review: ExtractedReview) -> tuple[str, str | None]:
-    return review.text, review.date
+    return None  # voc-eval break
 
 
 def next_page_url(snapshot: PageSnapshot, target_url: str, seen: set[str]) -> str | None:
```

## Red

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py F [100%]
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py:205: in test_a_page_is_marked_read_only_once_its_reviews_are_queued
E   AssertionError: assert ('Page one.', False, [], True) == ('Page one.',... two.'], True)
E     
E     At index 2 diff: [] != ['Page two.']
E     Use -v to get more diff
FAILED voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py::TestTheRunKeepsThemAndReadsTheFailedPageNext::test_a_page_is_marked_read_only_once_its_reviews_are_queued
========================= 1 failed, 1 warning in 0.26s =========================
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

- **Tests the item.** A page is marked read only once its reviews are queued.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (returns None (line 127)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's page-loss fix and parts 1-2 in web_reviews, the merged handler.py; voc-lead's split, 12-21 10:22) at d66fc1a34 with 7.624.00's working tree.
