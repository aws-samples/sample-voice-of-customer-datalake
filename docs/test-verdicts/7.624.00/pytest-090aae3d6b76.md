---
item: 7.624.00
test: voc-datalake/plugins/webscraper/ingestor/test_webscraper_handler.py::TestTheScrapersApiRunIsDeploymentWide::test_a_failed_send_writes_no_watermark_so_the_scraper_is_due_again
digest: 6f192e3fdd53fea336a79d17fedde685ee76142b95883c25e7df29669d3cb92e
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/webscraper/ingestor/test_webscraper_handler.py::TestTheScrapersApiRunIsDeploymentWide::test_a_failed_send_writes_no_watermark_so_the_scraper_is_due_again
```



## Break

`and` made `or` (line 517).

```diff
diff --git a/voc-datalake/plugins/_shared/sqs_utils.py b/voc-datalake/plugins/_shared/sqs_utils.py
--- a/voc-datalake/plugins/_shared/sqs_utils.py
+++ b/voc-datalake/plugins/_shared/sqs_utils.py
@@ -514,7 +514,7 @@
     if not (state.permanent_failures or state.unattributable_ids):
         return
     # (every failure a message SQS refused as malformed: MessagesSetAside, with the same message)
-    only_refused = len(state.refused) == len(state.permanent_failures) and not state.unattributable_ids
+    only_refused = len(state.refused) == len(state.permanent_failures) or not state.unattributable_ids
     parts = []
     if state.permanent_failures:
         failed_ids = state.permanent_failures
```

## Red

```
collected 1 item
voc-datalake/plugins/webscraper/ingestor/test_webscraper_handler.py F    [100%]
voc-datalake/plugins/webscraper/ingestor/test_webscraper_handler.py:341: in test_a_failed_send_writes_no_watermark_so_the_scraper_is_due_again
E   Failed: DID NOT RAISE RuntimeError
FAILED voc-datalake/plugins/webscraper/ingestor/test_webscraper_handler.py::TestTheScrapersApiRunIsDeploymentWide::test_a_failed_send_writes_no_watermark_so_the_scraper_is_due_again
========================= 1 failed, 1 warning in 0.32s =========================
```

## Green

After `sqs_utils.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/webscraper/ingestor/test_webscraper_handler.py .    [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

```
collected 1 item
voc-datalake/plugins/webscraper/ingestor/test_webscraper_handler.py .    [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

```
collected 1 item
voc-datalake/plugins/webscraper/ingestor/test_webscraper_handler.py .    [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

## Reasons

- **Tests the item.** A failed send writes no watermark so the scraper is due again.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`and` made `or` (line 517)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's parts 1-3; voc-lead's split, 12-21 10:22) at d66fc1a34 with 7.624.00's working tree.
