---
item: 7.626.00
test: voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py::TestThePlace::test_a_scraper_with_no_place_writes_none
digest: b6b7a0f00b19d336c160b010e841f1ba036c5021c6e2e8c3ace0dda687126933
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py::TestThePlace::test_a_scraper_with_no_place_writes_none
```



## Break

`False` made `True` (line 479).

```diff
diff --git a/voc-datalake/plugins/webscraper/ingestor/handler.py b/voc-datalake/plugins/webscraper/ingestor/handler.py
--- a/voc-datalake/plugins/webscraper/ingestor/handler.py
+++ b/voc-datalake/plugins/webscraper/ingestor/handler.py
@@ -476,7 +476,7 @@
             return 0, False
         stored = self.get_watermark(f'scraper_{scraper_id}_resume')
         if not stored:
-            return 0, False
+            return 0, True
         try:
             cursor = json.loads(stored)
         except ValueError:
```

## Red

```
collected 1 item
voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py F [100%]
voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py:101: in test_a_scraper_with_no_place_writes_none
E   AssertionError: assert 'scraper_a_resume' not in {'scraper_a_resume': '', 'scraper_a_last_run': '2026-12-21T12:00:00.217862+00:00'}
E    +  where {'scraper_a_resume': '', 'scraper_a_last_run': '2026-12-21T12:00:00.217862+00:00'} = <test_webscraper_resume_and_order.Runs object at 0xfe23ef203cb0>.store
FAILED voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py::TestThePlace::test_a_scraper_with_no_place_writes_none
========================= 1 failed, 1 warning in 0.31s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py . [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

```
collected 1 item
voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py . [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

```
collected 1 item
voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py . [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

## Reasons

- **Tests the item.** A scraper with no place writes none.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`False` made `True` (line 479)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.626.00's (voc-mp-d's app reviews deadline, cap nit and webscraper place; voc-lead 12-21 17:34) at 70aceb5cd with 7.626.00's working tree.
