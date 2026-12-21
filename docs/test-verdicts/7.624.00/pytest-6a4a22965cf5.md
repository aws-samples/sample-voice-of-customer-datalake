---
item: 7.624.00
test: voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py::TestTheReaderKeepsThePagesBeforeAFailedOne::test_a_browser_close_on_a_fresh_reads_first_page_is_the_sessions_failure_as_before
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py::TestTheReaderKeepsThePagesBeforeAFailedOne::test_a_browser_close_on_a_fresh_reads_first_page_is_the_sessions_failure_as_before
```



## Break

`False` made `True` (line 114).

```diff
diff --git a/voc-datalake/plugins/web_reviews/ingestor/target_reader.py b/voc-datalake/plugins/web_reviews/ingestor/target_reader.py
--- a/voc-datalake/plugins/web_reviews/ingestor/target_reader.py
+++ b/voc-datalake/plugins/web_reviews/ingestor/target_reader.py
@@ -111,7 +111,7 @@
     #: Pages already read by the backfill this read resumes (0 for a fresh read, and for a cursor at the first page).
     start_page: int = 0
     #: Whether this read resumes a stored cursor (its own first page that fails is then a ``failed`` stop).
-    resumed: bool = False
+    resumed: bool = True
     #: Whether a page without a new review ends the read (False while backfilling).
     stop_when_nothing_new: bool = True
```

## Red

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py F [100%]
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py:149: in test_a_browser_close_on_a_fresh_reads_first_page_is_the_sessions_failure_as_before
E   Failed: DID NOT RAISE BrowserConnectionClosed
FAILED voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py::TestTheReaderKeepsThePagesBeforeAFailedOne::test_a_browser_close_on_a_fresh_reads_first_page_is_the_sessions_failure_as_before
========================= 1 failed, 1 warning in 0.27s =========================
```

## Green

After `target_reader.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py . [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py . [100%]
========================= 1 passed, 1 warning in 0.25s =========================
```

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_page_failure.py . [100%]
========================= 1 passed, 1 warning in 0.25s =========================
```

## Reasons

- **Tests the item.** A browser close on a fresh reads first page is the sessions failure as before.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`False` made `True` (line 114)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's page-loss fix and parts 1-2 in web_reviews, the merged handler.py; voc-lead's split, 12-21 10:22) at d66fc1a34 with 7.624.00's working tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.624.00 (at 24fc181d1, tree b1fb598e): train 7.624.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.625.00 (at 956c28fc7, tree 8e1f81c1): train 7.625.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
