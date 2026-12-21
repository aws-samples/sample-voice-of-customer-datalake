---
item: 7.624.00
test: voc-datalake/lambda/stream/src/bedrock/model-check-read.test.ts::checkVerdicts > answers no check, and reads nothing, with no table
digest: 6d145e8aa8fb28958fb9b600cc9a5ce7ccab4a9ccd6944ff1b001de22d25fd90
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: d66fc1a34e114f0db112ab4bc4d27409d4fd64fd
tree: 25887c961b6240a9060217009c6c052f3427e417
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Two importer data-loss fixes: the web reviews ingestor keeps a later page's reviews when a page fails, and no ingestor's watermark moves before the reviews it covers are sent.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/bedrock/model-check-read.test.ts -t '^checkVerdicts > answers no check, and reads nothing, with no table$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (d66fc1a34 with S2b and voc-mp-d's parts 1-3 applied, unstaged; the ingestor's handler.py merged, 2d53db92) at d66fc1a34e114f0db112ab4bc4d27409d4fd64fd (tree 25887c96), the gate's own pinned command. The author's tree was not edited.

## Break

With an empty table name the check row is still read and its verdicts answered. In the scratch tree:

```diff
--- a/voc-datalake/lambda/stream/src/bedrock/model-override.ts
+++ b/voc-datalake/lambda/stream/src/bedrock/model-override.ts
@@ -176,2 +176,2 @@
-export async function checkVerdicts(docClient: DynamoDBDocumentClient, tableName: string): Promise<Verdicts> {
-  if (!tableName) return undefined;
+export async function checkVerdicts(docClient: DynamoDBDocumentClient, tableName: string): Promise<Verdicts> {
+  if (tableName === undefined) return undefined;
```

## Red

```
 ❯ src/bedrock/model-check-read.test.ts (8 tests | 1 failed | 7 skipped) 94ms
   ❯ checkVerdicts (8)
     × answers no check, and reads nothing, with no table 93ms
 Test Files  1 failed (1)
      Tests  1 failed | 7 skipped (8)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/bedrock/model-check-read.test.ts > checkVerdicts > answers no check, and reads nothing, with no table
AssertionError: expected { …(1) } to be undefined
- Expected:
+ Received:
 ❯ src/bedrock/model-check-read.test.ts:109:45
    109|     expect(await checkVerdicts(client, '')).toBeUndefined();
    110|     expect(client.send).not.toHaveBeenCalled();
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/bedrock/model-check-read.test.ts > checkVerdicts > answers no check, and reads nothing, with no table 83ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

```
 ✓ src/bedrock/model-check-read.test.ts > checkVerdicts > answers no check, and reads nothing, with no table 89ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

```
 ✓ src/bedrock/model-check-read.test.ts > checkVerdicts > answers no check, and reads nothing, with no table 90ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

## Reasons

- **tests_item**: the test pins one of 7.624.00 (S2b: the chat and the assistant's runs read the model check)'s rules, the one the break above breaks (with an empty table name the check row is still read and its verdicts answered).
- **real_path**: it drives the product's own code (model-override.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
