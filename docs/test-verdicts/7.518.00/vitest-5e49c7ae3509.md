---
item: 7.518.00
test: voc-datalake/lib/stacks/workspace-delete-worker.test.ts::the voc-workspace-delete job > voc-aggregates: reads and batch deletes of one workspace, its tombstones and its export rows' mark only
digest: 089545e2c4893dcb842307a15123051c8e68b04f6a436e9bbeecc3e6bd1ebff0
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-j/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M4, the discard, slice 1 (docs/multi-workspace.md, "Rollback, the 30 days, the cleanup and the discard"): an operator abandons the migration's copy before any cut-over, reviewed.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/workspace-delete-worker.test.ts -t '^the voc-workspace-delete job > voc-aggregates: reads and batch deletes of one workspace, its tombstones and its export rows'"'"' mark only$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run
changes), from the root of my scratch tree at 16f6402a9 (the same code as voc-mp-work's HEAD).

## Break

In `voc-datalake/lib/utils/migration-lock-grant.ts`, `'dynamodb:LeadingKeys': [MIGRATION_LOCK_PARTITION]` became `'dynamodb:LeadingKeys': ['MIGRATION#*']`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lib/utils/migration-lock-grant.ts b/voc-datalake/lib/utils/migration-lock-grant.ts
--- a/voc-datalake/lib/utils/migration-lock-grant.ts
+++ b/voc-datalake/lib/utils/migration-lock-grant.ts
@@ -13,5 +13,5 @@
 export function grantMigrationLockHold(role: iam.Role, aggregatesTable: dynamodb.ITable): void {
   role.addToPolicy(new iam.PolicyStatement({ actions: ['dynamodb:GetItem', 'dynamodb:UpdateItem'],
     resources: [aggregatesTable.tableArn],
-    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [MIGRATION_LOCK_PARTITION] } } }));
+    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['MIGRATION#*'] } } }));
 }
```

## Red

```
 ❯ lib/stacks/workspace-delete-worker.test.ts (49 tests | 1 failed | 48 skipped) 983ms
   ❯ the voc-workspace-delete job (27)
     × voc-aggregates: reads and batch deletes of one workspace, its tombstones and its export rows' mark only 25ms
 Test Files  1 failed (1)
      Tests  1 failed | 48 skipped (49)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/workspace-delete-worker.test.ts > the voc-workspace-delete job > voc-aggregates: reads and batch deletes of one workspace, its tombstones and its export rows' mark only
AssertionError: expected [ { actions: [ …(3) ], …(2) }, …(5) ] to strictly equal [ { actions: [ …(3) ], …(2) }, …(5) ]
- Expected
+ Received
-           "MIGRATION#lock",
+           "MIGRATION#*",
 ❯ lib/stacks/workspace-delete-worker.test.ts:306:30
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/workspace-delete-worker.test.ts > the voc-workspace-delete job > voc-aggregates: reads and batch deletes of one workspace, its tombstones and its export rows' mark only 11ms
 Test Files  1 passed (1)
      Tests  1 passed | 48 skipped (49)
```

```
 ✓ lib/stacks/workspace-delete-worker.test.ts > the voc-workspace-delete job > voc-aggregates: reads and batch deletes of one workspace, its tombstones and its export rows' mark only 11ms
 Test Files  1 passed (1)
      Tests  1 passed | 48 skipped (49)
```

```
 ✓ lib/stacks/workspace-delete-worker.test.ts > the voc-workspace-delete job > voc-aggregates: reads and batch deletes of one workspace, its tombstones and its export rows' mark only 11ms
 Test Files  1 passed (1)
      Tests  1 passed | 48 skipped (49)
```

## Reasons

The delete job's grant on voc-aggregates: reads and batch deletes of one workspace, its tombstones and its export rows' mark only. Real path: the whole CDK app synthesized, the role's statements read from the template; nothing mocked. Not a tautology: the expected statement is the test's own literal. Red on this break at its own assertion; green 3/3 after the restore. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its break run again here on the landing tree.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.518.00, for its own evaluator, voc-eval3, whose session was not running: a later carry (7.527.00) edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.518.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
