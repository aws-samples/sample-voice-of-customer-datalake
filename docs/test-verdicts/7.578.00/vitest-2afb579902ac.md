---
item: 7.578.00
test: voc-datalake/lib/stacks/engineering-bus.test.ts::the engineering bus > reads M3's freeze row, the mark and the guard for the board's writes, and names the table (3g3-c, slice 2)
digest: 09c2ce893d0fc7b3cda67a61ac9ee8d230ca0755fed6db969c5cb3397b7d65ba
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: 76ca25ebf
tree: 5ad220717216015f53c0fec8b9a1dbf905f49350
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-c Option A's rest, slice 2a: the engineering agents' writes are refused under M3's freeze, and M1 counts a live engineering run as busy (docs/multi-workspace.md, the cut-over mark's preconditions). Nothing changes before a freeze row or a mark exists, and only M3's script, its `run --apply` still refused, writes one.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/engineering-bus.test.ts -t '^the engineering bus > reads M3'"'"'s freeze row, the mark and the guard for the board'"'"'s writes, and names the table \(3g3-c, slice 2\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake` of a scratch tree whose `voc-datalake` was made equal to 0cee5f603 (the `tree` above), nothing overlaid, recorded at 0cee5f603.

## Break

The board's role loses its freeze-row, mark and guard GetItems, so the board's freeze read is denied and every write fails closed.

```diff
diff --git a/voc-datalake/lib/stacks/engineering-bus.ts b/voc-datalake/lib/stacks/engineering-bus.ts
--- a/voc-datalake/lib/stacks/engineering-bus.ts
+++ b/voc-datalake/lib/stacks/engineering-bus.ts
@@ -400,7 +400,7 @@
     grantKeyThrough(role, props.kmsKey, ['s3'], ['kms:Decrypt']);
     this.bus.grantPutEventsTo(role);
     // M3's freeze and the move (3g3-c Option A's rest, slice 2): the three rows, each its own GetItem, read only
-    grantFreezeRefusalReads(role, props.workspacesTable);
+    // grantFreezeRefusalReads(role, props.workspacesTable); // voc-eval break
     const board = createWorkerFunction(this, 'Board', {
       tree: 'engineering',
       functionName: props.uniqueName(ENGINEERING_BOARD_FUNCTION_BASE_NAME),
```

## Red

```
     × reads M3's freeze row, the mark and the guard for the board's writes, and names the table (3g3-c, slice 2) 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 38 skipped (39)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/engineering-bus.test.ts > the engineering bus > reads M3's freeze row, the mark and the guard for the board's writes, and names the table (3g3-c, slice 2)
AssertionError: expected [] to strictly equal [ { …(2) }, { …(2) }, { …(2) } ]
- Expected
+ Received
- [
-   {
-     "actions": [
-       "dynamodb:GetItem",
-     ],
-     "condition": {
-       "ForAllValues:StringEquals": {
-         "dynamodb:Attributes": [
-           "pk",
-           "sk",
-         ],
-       },
-       "ForAllValues:StringLike": {
-         "dynamodb:LeadingKeys": [
-           "MIGRATION#freeze",
-         ],
-       },
-       "Null": {
-         "dynamodb:Attributes": "false",
-       },
-       "StringEqualsIfExists": {
-         "dynamodb:Select": "SPECIFIC_ATTRIBUTES",
-       },
-     },
-   },
-   {
-     "actions": [
-       "dynamodb:GetItem",
-     ],
-     "condition": {
-       "ForAllValues:StringEquals": {
-         "dynamodb:Attributes": [
```

## Green

After `engineering-bus.ts` was copied back and compared byte-identical, three runs:

```
 ✓ lib/stacks/engineering-bus.test.ts > the engineering bus > reads M3's freeze row, the mark and the guard for the board's writes, and names the table (3g3-c, slice 2) 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 38 skipped (39)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-bus.test.ts > the engineering bus > reads M3's freeze row, the mark and the guard for the board's writes, and names the table (3g3-c, slice 2) 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 38 skipped (39)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-bus.test.ts > the engineering bus > reads M3's freeze row, the mark and the guard for the board's writes, and names the table (3g3-c, slice 2) 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 38 skipped (39)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

## Reasons

- **Tests the item.** Reads M3's freeze row, the mark and the guard for the board's writes, and names the table (3g3-c, slice 2).
- **Real path.** synthesizes the real processing stack with -c engineeringAgents=true and reads the board role's IAM statements; FREEZE_REFUSAL_READS (lib/test-support) is the pinned expectation, the stand-in for the three conditions grantFreezeRefusalReads writes
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the board's role loses its freeze-row, mark and guard GetItems, so the board's freeze read is denied and every write fails closed), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/248 on voc-lead's train 61 (its landing fixes, 76ca25ebf) (at 76ca25ebf, tree 5ad22071): train 61 (its landing fixes, 76ca25ebf) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
