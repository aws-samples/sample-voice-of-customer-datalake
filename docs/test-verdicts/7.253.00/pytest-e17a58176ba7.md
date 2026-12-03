---
item: 7.253.00
test: voc-datalake/lambda/api/test/test_connector_last_import.py::TestTheListings::test_each_connector_says_when_it_last_imported_null_when_never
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_connector_last_import.py::TestTheListings::test_each_connector_says_when_it_last_imported_null_when_never
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 5341ee683, the carry's base.

## Break

A key with no row answers '' rather than None.

```diff
diff --git a/voc-datalake/lambda/shared/connector_last_import.py b/voc-datalake/lambda/shared/connector_last_import.py
--- a/voc-datalake/lambda/shared/connector_last_import.py
+++ b/voc-datalake/lambda/shared/connector_last_import.py
@@ -100,4 +100,4 @@
     rows = _rows(table, [{WATERMARK_PARTITION_KEY: key} for key in ordered]) if ordered else []
     found = {row[WATERMARK_PARTITION_KEY]: row['value'] for row in rows
              if isinstance(row.get(WATERMARK_PARTITION_KEY), str) and isinstance(row.get('value'), str)}
-    return {pair: found.get(table_key) for pair, table_key in table_keys.items()}
+    return {pair: found.get(table_key, '') for pair, table_key in table_keys.items()}
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_connector_last_import.py F             [100%]
voc-datalake/lambda/api/test/test_connector_last_import.py:132: in test_each_connector_says_when_it_last_imported_null_when_never
E   AssertionError: assert [('ios1', '20... ('and1', '')] == [('ios1', '20...'and1', None)]
E     
E     At index 1 diff: ('and1', '') != ('and1', None)
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_connector_last_import.py::TestTheListings::test_each_connector_says_when_it_last_imported_null_when_never
========================= 1 failed, 1 warning in 0.53s =========================
```

## Green

After `connector_last_import.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_connector_last_import.py .             [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_connector_last_import.py .             [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_connector_last_import.py .             [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Each connector says when it last imported null when never.
- **Real path.** The real key builder and read (`shared/connector_last_import.py`, `shared/ingest_tables.py`), the scrapers handler's listings over the suite's moto world, the CDK stack synthesised and the real list_scrapers tool; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, times, grants and answers are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a key with no row answers '' rather than None), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/162 on voc-lead's carry of voc-mp-c's fed7cba87 as 7.251.00 (tree 10c5463c, at 5341ee683), the first record of this test: the Break, Red and Green above are this run's.
