---
item: 7.626.00
test: voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py::TestThePlace::test_its_row_says_how_many_pages_are_left_and_where_the_next_run_resumes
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py::TestThePlace::test_its_row_says_how_many_pages_are_left_and_where_the_next_run_resumes
```



## Break

The line dropped (line 500).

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
voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py F [100%]
voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py:81: in test_its_row_says_how_many_pages_are_left_and_where_the_next_run_resumes
E   AssertionError: assert ['Error scrap...meError', ...] == ['stopped bef... at page 23)']
E     
E     At index 0 diff: 'Error scraping https://example.com/a/11: NameError' != 'stopped before the time limit: 18 of its 40 pages left (its next run resumes at page 23)'
E     Left contains 11 more items, first extra item: 'Error scraping https://example.com/a/12: NameError'
E     Use -v to get more diff
FAILED voc-datalake/plugins/webscraper/ingestor/test_webscraper_resume_and_order.py::TestThePlace::test_its_row_says_how_many_pages_are_left_and_where_the_next_run_resumes
========================= 1 failed, 1 warning in 0.35s =========================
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
========================= 1 passed, 1 warning in 0.25s =========================
```

## Reasons

- **Tests the item.** Its row says how many pages are left and where the next run resumes.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the line dropped (line 500)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.626.00's (voc-mp-d's app reviews deadline, cap nit and webscraper place; voc-lead 12-21 17:34) at 70aceb5cd with 7.626.00's working tree.
