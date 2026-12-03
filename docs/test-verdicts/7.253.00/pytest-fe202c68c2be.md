---
item: 7.253.00
test: voc-datalake/lambda/api/test/test_connector_last_import.py::TestTheListings::test_a_workspaces_listing_reads_its_own_keys_through_the_real_wiring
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_connector_last_import.py::TestTheListings::test_a_workspaces_listing_reads_its_own_keys_through_the_real_wiring
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 5341ee683, the carry's base.

## Break

The listing reads the deployment's watermarks in a workspace.

```diff
diff --git a/voc-datalake/lambda/api/scrapers_handler.py b/voc-datalake/lambda/api/scrapers_handler.py
--- a/voc-datalake/lambda/api/scrapers_handler.py
+++ b/voc-datalake/lambda/api/scrapers_handler.py
@@ -578,7 +578,7 @@
     """``views`` each with ``field``: its config's ``_last_run`` watermark in the request's scope (an ISO time), null
     with none; unchanged when the Lambda has no watermarks table or the read fails or leaves keys unprocessed (logged
     by its type), and a view that is not an object unchanged, so the listing never fails on it."""
-    table = _watermarks(_request.scope())
+    table = _watermarks(None)
     if table is None:
         return views
     keys = [last_run_key(source, config) for source, config in configs]
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_connector_last_import.py F             [100%]
voc-datalake/lambda/api/test/test_connector_last_import.py:160: in test_a_workspaces_listing_reads_its_own_keys_through_the_real_wiring
E   AssertionError: assert [('ios1', Non...'and1', None)] == [('ios1', 'wo...'and1', None)]
E     
E     At index 0 diff: ('ios1', None) != ('ios1', 'workspace time')
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_connector_last_import.py::TestTheListings::test_a_workspaces_listing_reads_its_own_keys_through_the_real_wiring
========================= 1 failed, 1 warning in 0.53s =========================
```

## Green

After `scrapers_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_connector_last_import.py .             [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_connector_last_import.py .             [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_connector_last_import.py .             [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A workspaces listing reads its own keys through the real wiring.
- **Real path.** The real key builder and read (`shared/connector_last_import.py`, `shared/ingest_tables.py`), the scrapers handler's listings over the suite's moto world, the CDK stack synthesised and the real list_scrapers tool; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, times, grants and answers are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the listing reads the deployment's watermarks in a workspace), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/162 on voc-lead's carry of voc-mp-c's fed7cba87 as 7.251.00 (tree 10c5463c, at 5341ee683), the first record of this test: the Break, Red and Green above are this run's.
