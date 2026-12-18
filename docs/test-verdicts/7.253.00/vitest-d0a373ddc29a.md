---
item: 7.253.00
test: voc-datalake/lib/stacks/api-stack-scrapers-last-imports.test.ts::the scrapers API reads the last-run watermarks > is handed WATERMARKS_TABLE
digest: 7aa67540045e60132322201200a1f53451d66fd4ee98b4c54892e89e3a39c427
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: ab80989d4d0395ad4675c7ef541dc4a7164ec3b7
tree: 739adfa8932896736a58025e101c269a2d8b668b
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

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

## Break

The scrapers API is not handed WATERMARKS_TABLE.

```diff
diff --git a/voc-datalake/lib/stacks/api-data-lambdas.ts b/voc-datalake/lib/stacks/api-data-lambdas.ts
index 30fc75ba6..ee6c156e2 100644
--- a/voc-datalake/lib/stacks/api-data-lambdas.ts
+++ b/voc-datalake/lib/stacks/api-data-lambdas.ts
@@ -339,7 +339,7 @@
     timeout: cdk.Duration.seconds(120),
     memorySize: 1536, // CPU-bound: memory buys vCPU; keep CPU <= 60% of the share
     environment: { SECRETS_ARN: secretsArn, AGGREGATES_TABLE: aggregatesTable.tableName, RADAR_TABLE: radarTable.tableName, WEBSCRAPER_FUNCTION_NAME: webscraperFunctionName, ALLOWED_ORIGIN: allowedOrigin, POWERTOOLS_SERVICE_NAME: 'voc-scrapers-api', LOG_LEVEL: 'INFO', JOBS_TABLE: jobsTable.tableName, [ASSIST_WORKER_ENV]: scrapersWorkerName,
-      WATERMARKS_TABLE: watermarksTableName, ...scrapersWorkspaceEnv, ...scrapersWorkspaceSecretsEnv },
+      ...scrapersWorkspaceEnv, ...scrapersWorkspaceSecretsEnv },
     layers: [apiLayer],
     logGroup: ctx.logGroup('ScrapersApiLogs', ctx.uniqueName('voc-scrapers-api')),
   };
```

## Red

```
 ❯ lib/stacks/api-stack-scrapers-last-imports.test.ts (3 tests | 1 failed | 2 skipped) 1376ms
   ❯ the scrapers API reads the last-run watermarks (3)
     × is handed WATERMARKS_TABLE 4ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/api-stack-scrapers-last-imports.test.ts > the scrapers API reads the last-run watermarks > is handed WATERMARKS_TABLE
AssertionError: the given combination of arguments (undefined and string) is invalid for this assertion. You can use an array, a map, an object, a set, a string, or a weakset instead of a string
 ❯ lib/stacks/api-stack-scrapers-last-imports.test.ts:51:79
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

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
- **Re-recorded** by voc-eval3/1: Re-recorded at train 11's frozen 1454d1a9e (its carries moved this test's digest and the code the recorded break changed): the break remade on today's code (the same change to the same line), red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change and the landing fix (shared/workspace_deletes.py) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4, voc-lead's carry log): not carried by m3-2-freeze; replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 at 0cee5f603 as 7.253.00, taken for voc-eval3/1 (voc-eval's 21:05 and the Mac's 21:06, which gave voc-eval2 the moved CDK vitest): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 739adfa8 at ab80989d4d0395ad4675c7ef541dc4a7164ec3b7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
