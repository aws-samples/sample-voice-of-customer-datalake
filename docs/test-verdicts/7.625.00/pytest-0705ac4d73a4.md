---
item: 7.625.00
test: voc-datalake/plugins/webscraper/ingestor/test_webscraper_time_limit.py::test_with_time_for_every_page_every_scraper_runs
digest: 08eec917c55d179ab6b3b194ceafd4fcfa267e1378e9f7f99138e08bf33b863a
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

The agents read the model check too: a plan step and an engineering run start only on a model the deployment can call, falling within its family to one that passes, and are refused in the check's wor…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/webscraper/ingestor/test_webscraper_time_limit.py::test_with_time_for_every_page_every_scraper_runs
```



## Break

The line dropped (line 468).

```diff
diff --git a/voc-datalake/plugins/webscraper/ingestor/handler.py b/voc-datalake/plugins/webscraper/ingestor/handler.py
--- a/voc-datalake/plugins/webscraper/ingestor/handler.py
+++ b/voc-datalake/plugins/webscraper/ingestor/handler.py
@@ -497,7 +497,6 @@
                 read.stopped_at = index
                 break
             try:
-                items_before_page = read.items
                 for item in self._scrape_page(config, url):
                     read.items += 1
                     yield item
```

## Red

```
collected 1 item
voc-datalake/plugins/webscraper/ingestor/test_webscraper_time_limit.py F [100%]
voc-datalake/plugins/webscraper/ingestor/test_webscraper_time_limit.py:62: in test_with_time_for_every_page_every_scraper_runs
E   AssertionError: assert (4, ['scraper..._with_errors') == (4, ['scraper..., 'completed')
E     
E     At index 2 diff: 'completed_with_errors' != 'completed'
E     Use -v to get more diff
FAILED voc-datalake/plugins/webscraper/ingestor/test_webscraper_time_limit.py::test_with_time_for_every_page_every_scraper_runs
========================= 1 failed, 1 warning in 0.30s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/webscraper/ingestor/test_webscraper_time_limit.py . [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

```
collected 1 item
voc-datalake/plugins/webscraper/ingestor/test_webscraper_time_limit.py . [100%]
========================= 1 passed, 1 warning in 0.25s =========================
```

```
collected 1 item
voc-datalake/plugins/webscraper/ingestor/test_webscraper_time_limit.py . [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

## Reasons

- **Tests the item.** With time for every page every scraper runs.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the line dropped (line 468)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.625.00's (voc-mp-d's gaps part B; voc-lead 12-21 15:31) at 956c28fc7 with 7.625.00's working tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.626.00 (at 70aceb5cd, tree 69bf83bb): train 7.626.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
