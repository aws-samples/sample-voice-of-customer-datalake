---
item: 7.626.00
test: voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py::TestThePlace::test_a_stopped_scraper_reads_on_from_its_place_and_its_pass_then_ends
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py::TestThePlace::test_a_stopped_scraper_reads_on_from_its_place_and_its_pass_then_ends
```



## Break

`True` made `False` (line 487).

```diff
diff --git a/voc-datalake/plugins/webscraper/ingestor/handler.py b/voc-datalake/plugins/webscraper/ingestor/handler.py
--- a/voc-datalake/plugins/webscraper/ingestor/handler.py
+++ b/voc-datalake/plugins/webscraper/ingestor/handler.py
@@ -484,7 +484,7 @@
         index = cursor.get('index') if isinstance(cursor, dict) else None
         if type(index) is not int or not 0 < index < len(urls) or urls[index] != cursor.get('url'):
             return 0, True  # (the config changed since: a pass from its first page)
-        return index, True
+        return index, False
 
     def _scrape_urls(self, config: dict, scraper_id: str, urls: list[str],
                      start: int = 0) -> Generator[dict, None, _PagesRead]:
```

## Red

```
collected 1 item
voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py F [100%]
voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py:68: in test_a_stopped_scraper_reads_on_from_its_place_and_its_pass_then_ends
E   assert ([0, 1, 2, 3,..."index": 11}') == ([0, 1, 2, 3,... 16, ...], '')
E     
E     At index 3 diff: '{"url": "https://example.com/a/11", "index": 11}' != ''
E     Use -v to get more diff
FAILED voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py::TestThePlace::test_a_stopped_scraper_reads_on_from_its_place_and_its_pass_then_ends
========================= 1 failed, 1 warning in 0.31s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py . [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

```
collected 1 item
voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py . [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

```
collected 1 item
voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py . [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

## Reasons

- **Tests the item.** A stopped scraper reads on from its place and its pass then ends.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`True` made `False` (line 487)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.626.00's (voc-mp-d's app reviews deadline, cap nit and webscraper place; voc-lead 12-21 17:34) at 70aceb5cd with 7.626.00's working tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.626.00 (at 4adc07031, tree 63fc24b3): train 7.626.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
