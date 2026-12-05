---
item: 7.253.00
test: voc-datalake/lib/stacks/api-stack-scrapers-last-imports.test.ts::the scrapers API reads the last-run watermarks > touches voc-watermarks in no other statement
digest: 4a577ea5c475778f60902da49f2a20eac8b25aecc8c0cca057ec580cee96dec4
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: 3a35cad73
tree: 6d50bd377617f86a683cd066d7f8637b37b34377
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/api-stack-scrapers-last-imports.test.ts -t '^the scrapers API reads the last-run watermarks > touches voc-watermarks in no other statement$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's tree (the `tree` above); re-recorded at 1af767042 on the five's landing tree (2b36955e): its file or a fixture it reads changed. The author's tree was not edited.

## Break

The scrapers role may GetItem as well.

```diff
diff --git a/voc-datalake/lib/stacks/api-data-lambdas.ts b/voc-datalake/lib/stacks/api-data-lambdas.ts
--- a/voc-datalake/lib/stacks/api-data-lambdas.ts
+++ b/voc-datalake/lib/stacks/api-data-lambdas.ts
@@ -301,7 +301,7 @@
   // which the role already uses.
   const watermarksTableName = ctx.uniqueName('voc-watermarks');
   scrapersRole.addToPolicy(new iam.PolicyStatement({
-    sid: 'ScrapersLastImports', actions: ['dynamodb:BatchGetItem'],
+    sid: 'ScrapersLastImports', actions: ['dynamodb:BatchGetItem', 'dynamodb:GetItem'],
     resources: [stack.formatArn({ service: 'dynamodb', resource: 'table', resourceName: watermarksTableName })],
     conditions: {
       'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [...LAST_RUN_WATERMARK_KEYS] },
```

## Red

```
   → expected [ [ 'dynamodb:BatchGetItem', …(1) ] ] to strictly equal [ [ 'dynamodb:BatchGetItem' ] ]
 FAIL  lib/stacks/api-stack-scrapers-last-imports.test.ts > the scrapers API reads the last-run watermarks > touches voc-watermarks in no other statement
AssertionError: expected [ [ 'dynamodb:BatchGetItem', …(1) ] ] to strictly equal [ [ 'dynamodb:BatchGetItem' ] ]
- Expected
+ Received
     43|     expect(others.map((s) => s.actions)).toStrictEqual([['dynamodb:Bat…
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ lib/stacks/api-stack-scrapers-last-imports.test.ts > the scrapers API reads the last-run watermarks > touches voc-watermarks in no other statement 5ms
Test Files  1 passed (1)
Tests  1 passed | 2 skipped (3)
```

```
✓ lib/stacks/api-stack-scrapers-last-imports.test.ts > the scrapers API reads the last-run watermarks > touches voc-watermarks in no other statement 5ms
Test Files  1 passed (1)
Tests  1 passed | 2 skipped (3)
```

```
✓ lib/stacks/api-stack-scrapers-last-imports.test.ts > the scrapers API reads the last-run watermarks > touches voc-watermarks in no other statement 5ms
Test Files  1 passed (1)
Tests  1 passed | 2 skipped (3)
```

## Reasons

- **Tests the item.** Touches voc-watermarks in no other statement.
- **Real path.** The real key builder and read (`shared/connector_last_import.py`, `shared/ingest_tables.py`), the scrapers handler's listings over the suite's moto world, the CDK stack synthesised and the real list_scrapers tool; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the scrapers role may GetItem as well), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval2/1 on tree 6d50bd37 at 3a35cad73 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
