---
item: 7.624.00
test: voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py::TestTheRunKeepsThemAndReadsTheFailedPageNext::test_a_page_is_marked_read_only_once_its_reviews_are_queued
digest: bc716be745af2554dc2e16521027369a149899b9a2c92021a5c89e61c6df5a64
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
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py:208: in test_a_page_is_marked_read_only_once_its_reviews_are_queued
E   AssertionError: assert ('Page one.', False, [], True) == ('Page one.',... two.'], True)
E     
E     At index 2 diff: [] != ['Page two.']
E     Use -v to get more diff
FAILED voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py::TestTheRunKeepsThemAndReadsTheFailedPageNext::test_a_page_is_marked_read_only_once_its_reviews_are_queued
========================= 1 failed, 1 warning in 0.27s =========================
```

## Green

After `target_reader.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py . [100%]
========================= 1 passed, 1 warning in 0.25s =========================
```

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py . [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py . [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

## Reasons

- **Tests the item.** A page is marked read only once its reviews are queued.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (returns None (line 127)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's page-loss fix and parts 1-2 in web_reviews, the merged handler.py; voc-lead's split, 12-21 10:22) at d66fc1a34 with 7.624.00's working tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.624.00 (at 24fc181d1, tree b1fb598e): train 7.624.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.625.00 (at 956c28fc7, tree 8e1f81c1): train 7.625.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
