---
item: 7.626.00
test: voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py::test_a_metric_that_cannot_be_emitted_stops_nothing
digest: 74fe29d4e0886fc29c2ad213c21e7ba6d976af293112820a3922e2ef5525761b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 70aceb5cd
tree: 69bf83bb54e30fe296468f5ef8c8620fbc6330ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The importers run within their time: an app store collection stops before its part's time limit without moving its watermarks past what it read, and a webscraper that runs out of time resumes where i…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py::test_a_metric_that_cannot_be_emitted_stops_nothing
```



## Break

`is None` made `is not None` (line 198).

```diff
diff --git a/voc-datalake/plugins/_shared/app_reviews_utils.py b/voc-datalake/plugins/_shared/app_reviews_utils.py
--- a/voc-datalake/plugins/_shared/app_reviews_utils.py
+++ b/voc-datalake/plugins/_shared/app_reviews_utils.py
@@ -195,7 +195,7 @@
         return
 
     stopped = reviews if isinstance(reviews, StoppedForTime) else None
-    if stopped is None:
+    if stopped is not None:
         drop = check_review_drop(
             get_watermark_fn, set_watermark_fn,
             platform_label=platform_label, app_name=app_name, candidates=len(reviews),
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py F [100%]
voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py:91: in test_a_metric_that_cannot_be_emitted_stops_nothing
E   AssertionError: assert (2, 1, [call(...count', '2')]) == (2, 1, [])
E     
E     At index 2 diff: [call('MyApp_last_count', '2')] != []
E     Use -v to get more diff
FAILED voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py::test_a_metric_that_cannot_be_emitted_stops_nothing
========================= 1 failed, 1 warning in 0.15s =========================
```

## Green

After `app_reviews_utils.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py . [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py . [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py . [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

## Reasons

- **Tests the item.** A metric that cannot be emitted stops nothing.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`is None` made `is not None` (line 198)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.626.00's (voc-mp-d's app reviews deadline, cap nit and webscraper place; voc-lead 12-21 17:34) at 70aceb5cd with 7.626.00's working tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.626.00 (at 70aceb5cd, tree 69bf83bb): train 7.626.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
