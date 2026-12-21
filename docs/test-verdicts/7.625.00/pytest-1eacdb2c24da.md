---
item: 7.625.00
test: voc-datalake/plugins/webscraper/ingestor/test_webscraper_time_limit.py::test_out_of_time_it_stops_before_a_page_and_names_the_pages_not_read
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/webscraper/ingestor/test_webscraper_time_limit.py::test_out_of_time_it_stops_before_a_page_and_names_the_pages_not_read
```



## Break

The line dropped (line 465).

```diff
diff --git a/voc-datalake/plugins/webscraper/ingestor/handler.py b/voc-datalake/plugins/webscraper/ingestor/handler.py
--- a/voc-datalake/plugins/webscraper/ingestor/handler.py
+++ b/voc-datalake/plugins/webscraper/ingestor/handler.py
@@ -494,7 +494,6 @@
         read = _PagesRead()
         for index, url in enumerate(urls[start:], start):
             if index > start and not self._has_time():
-                read.stopped_at = index
                 break
             try:
                 items_before_page = read.items
```

## Red

```
collected 1 item
voc-datalake/plugins/webscraper/ingestor/test_webscraper_time_limit.py F [100%]
voc-datalake/plugins/webscraper/ingestor/test_webscraper_time_limit.py:69: in test_out_of_time_it_stops_before_a_page_and_names_the_pages_not_read
E   AssertionError: assert (11, 'complet..._run'], False) == (11, 'complet...sume'], False)
E     
E     At index 1 diff: 'completed' != 'completed_with_errors'
E     Use -v to get more diff
FAILED voc-datalake/plugins/webscraper/ingestor/test_webscraper_time_limit.py::test_out_of_time_it_stops_before_a_page_and_names_the_pages_not_read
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
========================= 1 passed, 1 warning in 0.26s =========================
```

```
collected 1 item
voc-datalake/plugins/webscraper/ingestor/test_webscraper_time_limit.py . [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

## Reasons

- **Tests the item.** Out of time it stops before a page and names the pages not read.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the line dropped (line 465)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.625.00's (voc-mp-d's gaps part B; voc-lead 12-21 15:31) at 956c28fc7 with 7.625.00's working tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.626.00 (at 70aceb5cd, tree 69bf83bb): train 7.626.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
