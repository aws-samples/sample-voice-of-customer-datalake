---
item: 7.253.00
test: voc-datalake/lambda/stream/src/assistant/tools/server/list-scrapers-last-import.test.ts::list_scrapers and the last imports > passes each connector's last_import_at and each scraper's last_run through, and leaves out a never
digest: 28f93be6eadc130ee1ec93dc47fd9ec882de2bf0fe15d40898be63a749659cb3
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/server/list-scrapers-last-import.test.ts -t '^list_scrapers and the last imports > passes each connector'"'"'s last_import_at and each scraper'"'"'s last_run through, and leaves out a never$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 5341ee683, the carry's base.

## Break

list_scrapers drops each connector's last_import_at.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/server/workspace.ts b/voc-datalake/lambda/stream/src/assistant/tools/server/workspace.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/server/workspace.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/server/workspace.ts
@@ -91,8 +91,6 @@
 /** App-review connectors and review pages (GET /scrapers/connectors): what each is and the Radar brand it feeds. */
 const CONNECTOR_FIELDS = [
   'source', 'id', 'app_name', 'app_id', 'package_name', 'url', 'enabled', 'frequency_minutes', 'source_id', 'radar_brand',
-  // When a run last finished reading it, scheduled or by hand (its _last_run watermark, lambda/shared/connector_last_import.py).
-  'last_import_at',
 ] as const;
 /**
  * What the workspace learned of each review site (GET /scrapers/review-methods; lambda/shared/web_review_methods.py):
```

## Red

```
     × passes each connector's last_import_at and each scraper's last_run through, and leaves out a never 11ms
 Test Files  1 failed (1)
      Tests  1 failed (1)
 FAIL  src/assistant/tools/server/list-scrapers-last-import.test.ts > list_scrapers and the last imports > passes each connector's last_import_at and each scraper's last_run through, and leaves out a never
AssertionError: expected [ { …(3) }, { …(3) } ] to strictly equal [ { …(4) }, { …(3) } ]
- Expected
+ Received
-     "last_import_at": "2026-12-02T18:04:00+00:00",
 ❯ src/assistant/tools/server/list-scrapers-last-import.test.ts:21:24
```

The failure is the test's own expectation, shown above.

## Green

After `workspace.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/tools/server/list-scrapers-last-import.test.ts > list_scrapers and the last imports > passes each connector's last_import_at and each scraper's last_run through, and leaves out a never 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 0 skipped (1)
```

```
 ✓ src/assistant/tools/server/list-scrapers-last-import.test.ts > list_scrapers and the last imports > passes each connector's last_import_at and each scraper's last_run through, and leaves out a never 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 0 skipped (1)
```

```
 ✓ src/assistant/tools/server/list-scrapers-last-import.test.ts > list_scrapers and the last imports > passes each connector's last_import_at and each scraper's last_run through, and leaves out a never 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 0 skipped (1)
```

## Reasons

- **Tests the item.** Passes each connector's last_import_at and each scraper's last_run through, and leaves out a never.
- **Real path.** The real key builder and read (`shared/connector_last_import.py`, `shared/ingest_tables.py`), the scrapers handler's listings over the suite's moto world, the CDK stack synthesised and the real list_scrapers tool; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (list_scrapers drops each connector's last_import_at), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
