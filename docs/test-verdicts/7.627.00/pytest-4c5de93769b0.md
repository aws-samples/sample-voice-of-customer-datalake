---
item: 7.627.00
test: voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py::test_a_collection_cut_short_is_sent_and_keeps_its_newest_date_back
digest: d1ab7094958f8bfe24e71e81fa8438a3387ed048e0c61734851c7b2956452fce
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 30e8fe5f7
tree: fd23de09fae26c5de7f37d2dd441d35c627b713e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's items: a persona's avatar retries and says when it could not be made, and the document editor opens as the page alone; and 7.626.00's app store gaps closed.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py::test_a_collection_cut_short_is_sent_and_keeps_its_newest_date_back
```



## Break

The line dropped (line 60).

```diff
diff --git a/voc-datalake/plugins/_shared/app_reviews_utils.py b/voc-datalake/plugins/_shared/app_reviews_utils.py
--- a/voc-datalake/plugins/_shared/app_reviews_utils.py
+++ b/voc-datalake/plugins/_shared/app_reviews_utils.py
@@ -57,7 +57,6 @@
     """The end of a collection its part's time cut short (``process_app_reviews``): counted and named; handed to the
     next part with no watermark written (True) when it may be (*next_part*), else its ``last_run`` written, keeping it
     to its frequency, and its newest date kept back (False)."""
-    _count_collection_stopped(platform_label, app_name)
     cut = f"{app_name}: collection stopped before the time limit after {stopped.started} of {stopped.total} storefronts"
     if next_part is not None:
         # (handed on: no last_run either, so the next part finds it due, and runs it first)
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py F [100%]
voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py:67: in test_a_collection_cut_short_is_sent_and_keeps_its_newest_date_back
E   AssertionError: assert (['MyApp: col...due run'], []) == (['MyApp: col...iOS MyApp'])])
E     
E     At index 1 diff: [] != [('AppReviewsCollectionStopped', ['app=iOS MyApp'])]
E     Use -v to get more diff
FAILED voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py::test_a_collection_cut_short_is_sent_and_keeps_its_newest_date_back
========================= 1 failed, 1 warning in 0.13s =========================
```

## Green

After `app_reviews_utils.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py . [100%]
========================= 1 passed, 1 warning in 0.10s =========================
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

- **Tests the item.** A collection cut short is sent and keeps its newest date back.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the line dropped (line 60)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.627.00's (voc-mp-d's items 1 and 3 and the avatars; voc-lead 12-21 21:34) at 30e8fe5f7 with 7.627.00's working tree.
