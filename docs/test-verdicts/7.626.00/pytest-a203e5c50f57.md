---
item: 7.626.00
test: voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py::TestThePlace::test_a_stopped_scraper_reads_on_from_its_place_and_its_pass_then_ends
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
voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py:66: in test_a_stopped_scraper_reads_on_from_its_place_and_its_pass_then_ends
E   assert ([0, 1, 2, 3,...ex": 11}', 12) == ([0, 1, 2, 3,... ...], '', 12)
E     
E     At index 3 diff: '{"url": "https://example.com/a/11", "index": 11}' != ''
E     Use -v to get more diff
FAILED voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py::TestThePlace::test_a_stopped_scraper_reads_on_from_its_place_and_its_pass_then_ends
========================= 1 failed, 1 warning in 0.29s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py . [100%]
========================= 1 passed, 1 warning in 0.25s =========================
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

- **Tests the item.** A stopped scraper reads on from its place and its pass then ends.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`True` made `False` (line 487)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.626.00's (voc-mp-d's app reviews deadline, cap nit and webscraper place; voc-lead 12-21 17:34) at 70aceb5cd with 7.626.00's working tree.
