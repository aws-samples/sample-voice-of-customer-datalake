---
item: 7.253.00
test: voc-datalake/lib/stacks/api-stack-scrapers-last-imports.test.ts::the scrapers API reads the last-run watermarks > is handed WATERMARKS_TABLE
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/api-stack-scrapers-last-imports.test.ts -t '^the scrapers API reads the last-run watermarks > is handed WATERMARKS_TABLE$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's tree (the `tree` above); re-recorded at 1af767042 on the five's landing tree (2b36955e): its file or a fixture it reads changed. The author's tree was not edited.

## Break

The scrapers API is not handed WATERMARKS_TABLE.

```diff
diff --git a/voc-datalake/lib/stacks/api-data-lambdas.ts b/voc-datalake/lib/stacks/api-data-lambdas.ts
--- a/voc-datalake/lib/stacks/api-data-lambdas.ts
+++ b/voc-datalake/lib/stacks/api-data-lambdas.ts
@@ -331,7 +331,7 @@
     timeout: cdk.Duration.seconds(120),
     memorySize: 1536, // CPU-bound: memory buys vCPU; keep CPU <= 60% of the share
     environment: { SECRETS_ARN: secretsArn, AGGREGATES_TABLE: aggregatesTable.tableName, WEBSCRAPER_FUNCTION_NAME: webscraperFunctionName, ALLOWED_ORIGIN: allowedOrigin, POWERTOOLS_SERVICE_NAME: 'voc-scrapers-api', LOG_LEVEL: 'INFO', JOBS_TABLE: jobsTable.tableName, [ASSIST_WORKER_ENV]: scrapersWorkerName,
-      WATERMARKS_TABLE: watermarksTableName, ...scrapersWorkspaceEnv, ...scrapersWorkspaceSecretsEnv },
+      ...scrapersWorkspaceEnv, ...scrapersWorkspaceSecretsEnv },
     layers: [apiLayer],
     logGroup: ctx.logGroup('ScrapersApiLogs', ctx.uniqueName('voc-scrapers-api')),
   };
```

## Red

```
     × is handed WATERMARKS_TABLE 4ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/api-stack-scrapers-last-imports.test.ts > the scrapers API reads the last-run watermarks > is handed WATERMARKS_TABLE
AssertionError: the given combination of arguments (undefined and string) is invalid for this assertion. You can use an array, a map, an object, a set, a string, or a weakset instead of a string
 ❯ lib/stacks/api-stack-scrapers-last-imports.test.ts:51:79
```

The failure is the test's own expectation, shown above.

## Green

After `api-data-lambdas.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ lib/stacks/api-stack-scrapers-last-imports.test.ts > the scrapers API reads the last-run watermarks > is handed WATERMARKS_TABLE 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ lib/stacks/api-stack-scrapers-last-imports.test.ts > the scrapers API reads the last-run watermarks > is handed WATERMARKS_TABLE 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ lib/stacks/api-stack-scrapers-last-imports.test.ts > the scrapers API reads the last-run watermarks > is handed WATERMARKS_TABLE 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **Tests the item.** Is handed WATERMARKS_TABLE.
- **Real path.** The real key builder and read (`shared/connector_last_import.py`, `shared/ingest_tables.py`), the scrapers handler's listings over the suite's moto world, the CDK stack synthesised and the real list_scrapers tool; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the scrapers API is not handed WATERMARKS_TABLE), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
