---
item: 7.253.00
test: voc-datalake/lambda/api/test/test_connector_last_import.py::TestTheListings::test_each_scraper_says_when_it_last_ran_outside_its_etag_and_a_non_object_is_listed_as_it_was
digest: 2b8a179ad6150f81fc39124017de11852ec49d3f4a25df63f70d16f85fc73fff
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Each app connector, review page and web scraper says when it last finished a run, scheduled or by hand: GET /scrapers/connectors answers `last_import_at` and GET /scrapers `last_run`, read from the ingestors' `_last_run` watermarks (the key each ingestor writes) in the request's scope, in batches of 100 with the layer's backoff; null when never, the field left out when the read fails or keys stay unprocessed or there is no watermarks table; a save never stores it; the scrapers role may BatchGetItem only those keys; the assistant's list_scrapers passes both on.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_connector_last_import.py::TestTheListings::test_each_scraper_says_when_it_last_ran_outside_its_etag_and_a_non_object_is_listed_as_it_was
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 5341ee683, the carry's base.

## Break

A scraper's last run is put inside its etag'd record before the etag.

```diff
diff --git a/voc-datalake/lambda/api/scrapers_handler.py b/voc-datalake/lambda/api/scrapers_handler.py
--- a/voc-datalake/lambda/api/scrapers_handler.py
+++ b/voc-datalake/lambda/api/scrapers_handler.py
@@ -283,8 +283,8 @@
         logger.warning('Could not read scraper configs', extra={'error_type': type(e).__name__})
         return {'scrapers': []}
     # Each with its computed `etag`, the version a save's `base_etag` names, then (outside it) its last run.
-    listed = [config_write_guard.with_etag(c) for c in configs]
-    return {'scrapers': _with_last_import(listed, [(WEBSCRAPER_PLUGIN, c) for c in listed], LAST_RUN_FIELD)}
+    listed = _with_last_import(list(configs), [(WEBSCRAPER_PLUGIN, c) for c in configs], LAST_RUN_FIELD)
+    return {'scrapers': [config_write_guard.with_etag(c) if isinstance(c, dict) else c for c in listed]}
 
 
 # --- Bounds on the save route ---------------------------------------------------
```

## Red

```
E   AssertionError: assert [{'id': 'sc1'...not a config'] == [{'id': 'sc1'...not a config']
E     
E     At index 0 diff: {'id': 'sc1', 'name': 'Reviews', 'urls': ['https://reviews.example/a'], 'last_run': '2026-12-02T06:00:00+00:00', 'etag': 'd4761ee95a63f28a'} != {'id': 'sc1', 'name': 'Reviews', 'urls': ['https://reviews.example/a'], 'etag': '4c9d042abf3fbf69', 'last_run': '2026-12-02T06:00:00+00:00'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_connector_last_import.py::TestTheListings::test_each_scraper_says_when_it_last_ran_outside_its_etag_and_a_non_object_is_listed_as_it_was
============================== 1 failed in 0.57s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_connector_last_import.py::TestTheListings::test_each_scraper_says_when_it_last_ran_outside_its_etag_and_a_non_object_is_listed_as_it_was
============================== 1 passed in 0.55s ===============================
```

```
============================== 1 passed in 0.53s ===============================
```

```
============================== 1 passed in 0.71s ===============================
```

## Reasons

- **Tests the item.** Each scraper says when it last ran outside its etag and a non object is listed as it was.
- **Real path.** The real key builder and read (`shared/connector_last_import.py`, `shared/ingest_tables.py`), the scrapers handler's listings over the suite's moto world, the CDK stack synthesised and the real list_scrapers tool; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, times, grants and answers are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a scraper's last run is put inside its etag'd record before the etag), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/162 on voc-lead's carry of voc-mp-c's fed7cba87 as 7.251.00 (tree 10c5463c, at 5341ee683), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.253.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
