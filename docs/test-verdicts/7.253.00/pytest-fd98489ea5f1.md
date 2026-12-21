---
item: 7.253.00
test: voc-datalake/lambda/api/test/test_scrapers_handler_mutation.py::test_a_save_never_stores_the_listings_last_run
digest: f022ef6f96aa8c9207a7b42b060d4232b0af31803c3b9124dfa5d761529d152f
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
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

Each app connector, review page and web scraper says when it last finished a run, scheduled or by hand: GET /scrapers/connectors answers `last_import_at` and GET /scrapers `last_run`, read from the ingestors' `_last_run` watermarks (the key each ingestor writes) in the request's scope, in batches of 100 with the layer's backoff; null when never, the field left out when the read fails or keys stay unprocessed or there is no watermarks table; a save never stores it; the scrapers role may BatchGetItem only those keys; the assistant's list_scrapers passes both on.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_scrapers_handler_mutation.py::test_a_save_never_stores_the_listings_last_run
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 5341ee683, the carry's base.

## Break

A save stores the listing's last_run.

```diff
diff --git a/voc-datalake/lambda/api/scrapers_handler.py b/voc-datalake/lambda/api/scrapers_handler.py
--- a/voc-datalake/lambda/api/scrapers_handler.py
+++ b/voc-datalake/lambda/api/scrapers_handler.py
@@ -398,7 +398,6 @@
     # A record sent back as it was read carries its computed `etag`: never stored.
     scraper = config_write_guard.without_etag(scraper)
     # Its last run is the listing's too (a watermark), never stored.
-    scraper.pop(LAST_RUN_FIELD, None)
     error = _scraper_shape_error(scraper) or scraper_url_error(scraper, validate_url)
     if error is not None:
         raise ValidationError(error)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_scrapers_handler_mutation.py F         [100%]
voc-datalake/lambda/api/test/test_scrapers_handler_mutation.py:889: in test_a_save_never_stores_the_listings_last_run
E   AssertionError: assert [{'id': 's1',...00:00+00:00'}] == [{'id': 's1'}]
E     
E     At index 0 diff: {'id': 's1', 'last_run': '2026-12-02T06:00:00+00:00'} != {'id': 's1'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_scrapers_handler_mutation.py::test_a_save_never_stores_the_listings_last_run
========================= 1 failed, 1 warning in 0.59s =========================
```

## Green

After `scrapers_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_scrapers_handler_mutation.py .         [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_scrapers_handler_mutation.py .         [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_scrapers_handler_mutation.py .         [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

## Reasons

- **Tests the item.** A save never stores the listings last run.
- **Real path.** The real key builder and read (`shared/connector_last_import.py`, `shared/ingest_tables.py`), the scrapers handler's listings over the suite's moto world, the CDK stack synthesised and the real list_scrapers tool; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, times, grants and answers are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a save stores the listing's last_run), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/162 on voc-lead's carry of voc-mp-c's fed7cba87 as 7.251.00 (tree 10c5463c, at 5341ee683), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/165 on voc-lead's carry of 7.253.00 (tree 06d8fbcd, at ddfc6c064): the release's number in a comment of its file moved (7.251.00 to 7.253.00), which moved its digest; the test is unchanged. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.253.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval/248 on voc-lead's train carry of 7.613.00 (at ab80989d4, tree 739adfa8), for its own evaluator, voc-eval2: train carry of 7.613.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.626.00 (at 70aceb5cd, tree 69bf83bb): train 7.626.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
