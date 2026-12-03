---
item: 7.247.00
test: voc-datalake/lambda/stream/src/tools/source-runs-recent.test.ts::readRecentSourceRuns > queries the newest runs of the source, newest first, up to the limit
digest: ecefe919008e36db3d1a133786023a3b22ba86ca62a6d4278256318d230e5c21
verdict: ACCEPT
evaluator: voc-eval/158
author: voc-mp-c/author
sha: 3d986600e
tree: 5f8172c29d731e59ce9ba6abb29ef51fadebd4b4
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

On the chat page the assistant can see what is set up and what is running: list_scrapers, get_scraper_status, list_review_site_methods, and for administrators get_source_run, list_source_runs and list_import_runs, each read in the caller's verified workspace scope and refused before any call for a scope that was not verified; no setup write; one guidance line naming only the reads the caller has; think steps never offered list_import_runs; the manual import API read only for its history; the recall sends the caller's workspace.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/tools/source-runs-recent.test.ts -t '^readRecentSourceRuns > queries the newest runs of the source, newest first, up to the limit$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 3d986600e, the carry's base.

## Break

A source's recent runs are read oldest first.

```diff
diff --git a/voc-datalake/lambda/stream/src/tools/source-runs.ts b/voc-datalake/lambda/stream/src/tools/source-runs.ts
--- a/voc-datalake/lambda/stream/src/tools/source-runs.ts
+++ b/voc-datalake/lambda/stream/src/tools/source-runs.ts
@@ -29,7 +29,7 @@
     TableName: tableName,
     KeyConditionExpression: 'pk = :pk',
     ExpressionAttributeValues: { ':pk': sourceRunPartition(workspace, source) },
-    ScanIndexForward: false,
+    ScanIndexForward: true,
     Limit: limit,
   }));
   return (result.Items ?? []).flatMap((item) => {
```

## Red

```
     × queries the newest runs of the source, newest first, up to the limit 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 1 skipped (2)
 FAIL  src/tools/source-runs-recent.test.ts > readRecentSourceRuns > queries the newest runs of the source, newest first, up to the limit
AssertionError: expected QueryCommand{ …(6) } to match object { input: { …(4) } }
- Expected
+ Received
- {
+ QueryCommand {
-     "ScanIndexForward": false,
+     "ScanIndexForward": true,
 ❯ src/tools/source-runs-recent.test.ts:21:28
```

The failure is the test's own expectation, shown above.

## Green

After `source-runs.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/tools/source-runs-recent.test.ts > readRecentSourceRuns > queries the newest runs of the source, newest first, up to the limit 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/tools/source-runs-recent.test.ts > readRecentSourceRuns > queries the newest runs of the source, newest first, up to the limit 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/tools/source-runs-recent.test.ts > readRecentSourceRuns > queries the newest runs of the source, newest first, up to the limit 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

## Reasons

- **Tests the item.** Queries the newest runs of the source, newest first, up to the limit.
- **Real path.** The real tools (`server/source-tools.ts`, `server/workspace.ts`, the registry, the guidance and the internal invoker) over the suite's fake deps and fake domain routes; nothing of the rules under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a source's recent runs are read oldest first), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
