---
item: 7.626.00
test: voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py::TestThePlace::test_a_resumed_pass_the_time_cuts_again_moves_its_place_on
digest: e1c6750e0ce37dcea538de494a569762d1a1799bfab7bed5287981e7cd531edc
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 4adc07031
tree: 63fc24b3ccda345f543cbdb534ab3fe29ec0c7f4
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py::TestThePlace::test_a_resumed_pass_the_time_cuts_again_moves_its_place_on
```



## Break

'scraper_{scraper_id}_resume' made 'voc-eval' (line 477).

```diff
diff --git a/voc-datalake/plugins/webscraper/ingestor/handler.py b/voc-datalake/plugins/webscraper/ingestor/handler.py
--- a/voc-datalake/plugins/webscraper/ingestor/handler.py
+++ b/voc-datalake/plugins/webscraper/ingestor/handler.py
@@ -474,7 +474,7 @@
         whether a cursor is stored at all. A scraper of one page has no later page to resume at: nothing is read."""
         if len(urls) < 2:
             return 0, False
-        stored = self.get_watermark(f'scraper_{scraper_id}_resume')
+        stored = self.get_watermark(f'voc-eval')
         if not stored:
             return 0, False
         try:
```

## Red

```
collected 1 item
voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py F [100%]
voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py:85: in test_a_resumed_pass_the_time_cuts_again_moves_its_place_on
E   assert ([0, 1, 2, 3, 4, 5, ...], 11) == ([11, 12, 13,... 16, ...], 22)
E     
E     At index 0 diff: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10] != [11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21]
E     Use -v to get more diff
FAILED voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py::TestThePlace::test_a_resumed_pass_the_time_cuts_again_moves_its_place_on
========================= 1 failed, 1 warning in 0.32s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py . [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py . [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py . [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

## Reasons

- **Tests the item.** A resumed pass the time cuts again moves its place on.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('scraper_{scraper_id}_resume' made 'voc-eval' (line 477)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.626.00's (voc-mp-d's app reviews deadline, cap nit and webscraper place; voc-lead 12-21 17:34) at 70aceb5cd with 7.626.00's working tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.626.00 (at 4adc07031, tree 63fc24b3): train 7.626.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
