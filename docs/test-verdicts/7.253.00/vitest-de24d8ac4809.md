---
item: 7.253.00
test: voc-datalake/lib/stacks/api-stack-scrapers-last-imports.test.ts::the scrapers API reads the last-run watermarks > may BatchGetItem voc-watermarks by name, held to the _last_run keys
digest: 13afb4b46d7239e56f198bc9f373d319746e1c43bc70322f15a198937f886fc1
verdict: ACCEPT
evaluator: voc-eval/228
author: voc-mp-c/author
sha: 1af767042
tree: 2b36955e7a57b90a4eca4fec87a497811e3b4539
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/api-stack-scrapers-last-imports.test.ts -t '^the scrapers API reads the last-run watermarks > may BatchGetItem voc-watermarks by name, held to the _last_run keys$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's tree (the `tree` above); re-recorded at 1af767042 on the five's landing tree (2b36955e): its file or a fixture it reads changed. The author's tree was not edited.

## Break

The scrapers role may BatchGetItem any watermark key.

```diff
diff --git a/voc-datalake/lib/stacks/api-data-lambdas.ts b/voc-datalake/lib/stacks/api-data-lambdas.ts
--- a/voc-datalake/lib/stacks/api-data-lambdas.ts
+++ b/voc-datalake/lib/stacks/api-data-lambdas.ts
@@ -304,8 +304,6 @@
     sid: 'ScrapersLastImports', actions: ['dynamodb:BatchGetItem'],
     resources: [stack.formatArn({ service: 'dynamodb', resource: 'table', resourceName: watermarksTableName })],
     conditions: {
-      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [...LAST_RUN_WATERMARK_KEYS] },
-      Null: { 'dynamodb:LeadingKeys': 'false' },
     },
   }));
   // No Marketplace grant: the scrapers API invokes only allowlisted TEXT models,
```

## Red

```
     × may BatchGetItem voc-watermarks by name, held to the _last_run keys 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/api-stack-scrapers-last-imports.test.ts > the scrapers API reads the last-run watermarks > may BatchGetItem voc-watermarks by name, held to the _last_run keys
AssertionError: expected { Sid: 'ScrapersLastImports', …(3) } to match object { …(2) }
- Expected
+ Received
-   "Condition": {
-     "ForAllValues:StringLike": {
-       "dynamodb:LeadingKeys": [
-         "app_reviews_ios#*_last_run",
-         "app_reviews_android#*_last_run",
-         "web_reviews#target_*_last_run",
-         "webscraper#scraper_*_last_run",
-         "WS#*#app_reviews_ios#*_last_run",
-         "WS#*#app_reviews_android#*_last_run",
-         "WS#*#web_reviews#target_*_last_run",
-         "WS#*#webscraper#scraper_*_last_run",
-       ],
-     },
-     "Null": {
-       "dynamodb:LeadingKeys": "false",
-     },
-   },
 ❯ lib/stacks/api-stack-scrapers-last-imports.test.ts:32:19
```

The failure is the test's own expectation, shown above.

## Green

After `api-data-lambdas.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ lib/stacks/api-stack-scrapers-last-imports.test.ts > the scrapers API reads the last-run watermarks > may BatchGetItem voc-watermarks by name, held to the _last_run keys 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ lib/stacks/api-stack-scrapers-last-imports.test.ts > the scrapers API reads the last-run watermarks > may BatchGetItem voc-watermarks by name, held to the _last_run keys 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ lib/stacks/api-stack-scrapers-last-imports.test.ts > the scrapers API reads the last-run watermarks > may BatchGetItem voc-watermarks by name, held to the _last_run keys 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **Tests the item.** May BatchGetItem voc-watermarks by name, held to the _last_run keys.
- **Real path.** The real key builder and read (`shared/connector_last_import.py`, `shared/ingest_tables.py`), the scrapers handler's listings over the suite's moto world, the CDK stack synthesised and the real list_scrapers tool; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the scrapers role may BatchGetItem any watermark key), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
