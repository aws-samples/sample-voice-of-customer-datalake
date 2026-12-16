---
item: 7.578.00
test: voc-datalake/lib/stacks/engineering-bus.test.ts::the engineering bus > reads M3's freeze row, the mark and the guard for the board's writes, and names the table (3g3-c, slice 2)
digest: 65be2e47c5826fb109071b34590643e11662b72fa7341bc6f0a1c5c19f8a5d56
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: b68847af2
tree: 3f916da1d660c89d2a84677a3295a83d1ada6014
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
 ❯ lib/stacks/engineering-bus.test.ts (41 tests | 1 failed | 40 skipped) 4206ms
   ❯ the engineering bus (41)
     × reads M3's freeze row, the mark and the guard for the board's writes, and names the table (3g3-c, slice 2) 9ms
 Test Files  1 failed (1)
      Tests  1 failed | 40 skipped (41)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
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
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/engineering-bus.test.ts > the engineering bus > reads M3's freeze row, the mark and the guard for the board's writes, and names the table (3g3-c, slice 2) 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 40 skipped (41)
```

```
 ✓ lib/stacks/engineering-bus.test.ts > the engineering bus > reads M3's freeze row, the mark and the guard for the board's writes, and names the table (3g3-c, slice 2) 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 40 skipped (41)
```

```
 ✓ lib/stacks/engineering-bus.test.ts > the engineering bus > reads M3's freeze row, the mark and the guard for the board's writes, and names the table (3g3-c, slice 2) 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 40 skipped (41)
```

## Reasons

- **Tests the item.** Reads M3's freeze row, the mark and the guard for the board's writes, and names the table (3g3-c, slice 2).
- **Real path.** synthesizes the real processing stack with -c engineeringAgents=true and reads the board role's IAM statements; FREEZE_REFUSAL_READS (lib/test-support) is the pinned expectation, the stand-in for the three conditions grantFreezeRefusalReads writes
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the board's role loses its freeze-row, mark and guard GetItems, so the board's freeze read is denied and every write fails closed), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval2/1 on tree 3f916da1 at b68847af2 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 16:30 call (the bus patches' lint).
