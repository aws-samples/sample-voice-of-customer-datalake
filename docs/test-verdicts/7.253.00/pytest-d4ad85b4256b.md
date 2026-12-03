---
item: 7.253.00
test: voc-datalake/lambda/api/test/test_connector_last_import.py::TestTheListings::test_each_scraper_says_when_it_last_ran_outside_its_etag_and_a_non_object_is_listed_as_it_was
digest: dc84bfb4ee644a24f711daf13555b13d1ee956fca28a0ab0ade616c7d3b056e2
verdict: ACCEPT
evaluator: voc-eval/162
author: voc-mp-c/author
sha: 5341ee683
tree: 10c5463c4325050b630dda6929e405c152c978b4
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
collected 1 item
voc-datalake/lambda/api/test/test_connector_last_import.py F             [100%]
voc-datalake/lambda/api/test/test_connector_last_import.py:139: in test_each_scraper_says_when_it_last_ran_outside_its_etag_and_a_non_object_is_listed_as_it_was
E   AssertionError: assert [{'id': 'sc1'...not a config'] == [{'id': 'sc1'...not a config']
E     
E     At index 0 diff: {'id': 'sc1', 'name': 'Reviews', 'urls': ['https://reviews.example/a'], 'last_run': '2026-12-02T06:00:00+00:00', 'etag': 'd4761ee95a63f28a'} != {'id': 'sc1', 'name': 'Reviews', 'urls': ['https://reviews.example/a'], 'etag': '4c9d042abf3fbf69', 'last_run': '2026-12-02T06:00:00+00:00'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_connector_last_import.py::TestTheListings::test_each_scraper_says_when_it_last_ran_outside_its_etag_and_a_non_object_is_listed_as_it_was
========================= 1 failed, 1 warning in 0.55s =========================
```

## Green

After `scrapers_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_connector_last_import.py .             [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_connector_last_import.py .             [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_connector_last_import.py .             [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Each scraper says when it last ran outside its etag and a non object is listed as it was.
- **Real path.** The real key builder and read (`shared/connector_last_import.py`, `shared/ingest_tables.py`), the scrapers handler's listings over the suite's moto world, the CDK stack synthesised and the real list_scrapers tool; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, times, grants and answers are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a scraper's last run is put inside its etag'd record before the etag), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/162 on voc-lead's carry of voc-mp-c's fed7cba87 as 7.251.00 (tree 10c5463c, at 5341ee683), the first record of this test: the Break, Red and Green above are this run's.
