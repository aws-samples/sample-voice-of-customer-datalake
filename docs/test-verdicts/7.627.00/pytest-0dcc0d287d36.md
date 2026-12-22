---
item: 7.627.00
test: voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py::TestThePlace::test_a_manual_run_now_the_time_cuts_stores_its_own_place
digest: 8913e1223b2231dfcab83241cb815c964baf2e5985ab259b1df87c8e895b6e47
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py::TestThePlace::test_a_manual_run_now_the_time_cuts_stores_its_own_place
```



## Break

A manual Run now resumes at the scheduled run's saved place, so the place its own cut stores is past that one, not its own (items 2 and 4's fix reverted).

```diff
diff --git a/voc-datalake/plugins/webscraper/ingestor/handler.py b/voc-datalake/plugins/webscraper/ingestor/handler.py
--- a/voc-datalake/plugins/webscraper/ingestor/handler.py
+++ b/voc-datalake/plugins/webscraper/ingestor/handler.py
@@ -555,7 +555,7 @@
             urls = self._get_urls_to_scrape(config)
             start, had_cursor = self._resume_at(scraper_id, urls)
             if self.execution_id:
-                start = 0  # (a manual Run now reads from page 1; its pass ends or stores a place as any other)
+                pass
             if start:
                 logger.info(f"Scraper {scraper_name} resumes at page {start + 1} of {len(urls)}")
             read = yield from self._scrape_urls(config, scraper_id, urls, start)
```

## Red

```
collected 1 item
voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py F [100%]
voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py:123: in test_a_manual_run_now_the_time_cuts_stores_its_own_place
E   assert 22 == 11
FAILED voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py::TestThePlace::test_a_manual_run_now_the_time_cuts_stores_its_own_place
========================= 1 failed, 1 warning in 0.30s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py . [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

```
collected 1 item
voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py . [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

```
collected 1 item
voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py . [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

## Reasons

- **Tests the item.** A manual run now the time cuts stores its own place.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a manual Run now resumes at the scheduled run's saved place, so the place its own cut stores is past that one, not its own (items 2 and 4's fix reverted)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.627.00's (voc-mp-d's items 2 and 4, carried onto 30e8fe5f7; voc-lead 12-21 21:40) at 30e8fe5f7 with 7.627.00's working tree.
