---
item: 7.518.00
test: voc-datalake/lib/stacks/workspace-delete-worker.test.ts::the voc-workspace-delete job > voc-aggregates: reads and batch deletes of one workspace, its tombstones and its export rows' mark only
digest: 485c4c069a01b6c41c60b6fc6f148f5f9858a608ff7498107150ad1e379fd414
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
sha: 16f6402a9e84b40c4a311845fcc7de734bc03089
tree: dad8343324350f6ad87a1f957a6a2baf4dd2b221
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
index ca24bd34b..e19c4c6fc 100644
--- a/voc-datalake/lib/utils/migration-lock-grant.ts
+++ b/voc-datalake/lib/utils/migration-lock-grant.ts
@@ -13,5 +13,5 @@ export const MIGRATION_LOCK_PARTITION = 'MIGRATION#lock';
 export function grantMigrationLockHold(role: iam.Role, aggregatesTable: dynamodb.ITable): void {
   role.addToPolicy(new iam.PolicyStatement({ actions: ['dynamodb:GetItem', 'dynamodb:UpdateItem'],
     resources: [aggregatesTable.tableArn],
-    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [MIGRATION_LOCK_PARTITION] } } }));
+    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['MIGRATION#*'] } } }));
 }
```

## Red

```
 × lib/stacks/workspace-delete-worker.test.ts > the voc-workspace-delete job > voc-aggregates: reads and batch deletes of one workspace, its tombstones and its export rows' mark only 15ms
 Test Files  1 failed (1)
      Tests  1 failed | 44 skipped (45)
 FAIL  lib/stacks/workspace-delete-worker.test.ts > the voc-workspace-delete job > voc-aggregates: reads and batch deletes of one workspace, its tombstones and its export rows' mark only
AssertionError: expected [ { actions: [ …(3) ], …(2) }, …(4) ] to strictly equal [ { actions: [ …(3) ], …(2) }, …(4) ]
```

## Green

Three runs after restoring the file (byte-equal), one at a time.

```
 ✓ lib/stacks/workspace-delete-worker.test.ts > the voc-workspace-delete job > voc-aggregates: reads and batch deletes of one workspace, its tombstones and its export rows' mark only 12ms
 Test Files  1 passed (1)
      Tests  1 passed | 44 skipped (45)
```

```
 ✓ lib/stacks/workspace-delete-worker.test.ts > the voc-workspace-delete job > voc-aggregates: reads and batch deletes of one workspace, its tombstones and its export rows' mark only 12ms
 Test Files  1 passed (1)
      Tests  1 passed | 44 skipped (45)
```

```
 ✓ lib/stacks/workspace-delete-worker.test.ts > the voc-workspace-delete job > voc-aggregates: reads and batch deletes of one workspace, its tombstones and its export rows' mark only 12ms
 Test Files  1 passed (1)
      Tests  1 passed | 44 skipped (45)
```

## Reasons

The delete job's grant on voc-aggregates: reads and batch deletes of one workspace, its tombstones and its export rows' mark only. Real path: the whole CDK app synthesized, the role's statements read from the template; nothing mocked. Not a tautology: the expected statement is the test's own literal. Red on this break at its own assertion; green 3/3 after the restore. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its break run again here on the landing tree.
