---
item: 7.345.00
test: voc-datalake/lib/stacks/processing-stack-retention.test.ts::voc-retention worker > reads the default slug's guard for its workspace id only (7.345.00: the migration's default while it copies)
digest: 6dd5a7bbd8c84ff483a3d01b0f279423076bc01cceb9b3f19744e618ba34f7f6
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 0923098b3
tree: 85788b6af8da44e424d1cb9af43b37374cc0fc96
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M2f of the migration into default (docs/multi-workspace.md, the row families' "Feedback forms" and "Prototype pins"): the forms copy, by an operator script, under the migration lock per page…

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/processing-stack-retention.test.ts -t '^voc-retention worker > reads the default slug'"'"'s guard for its workspace id only \(7\.345\.00: the migration'"'"'s default while it copies\)$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

## Break

The default slug's guard is read with status too.

```diff
diff --git a/voc-datalake/lib/stacks/retention-worker.ts b/voc-datalake/lib/stacks/retention-worker.ts
--- a/voc-datalake/lib/stacks/retention-worker.ts
+++ b/voc-datalake/lib/stacks/retention-worker.ts
@@ -194,7 +194,7 @@
  *  workspace, the worker reads the freeze row and, under it, the mark (`migrating_default`), and the reverse reach reads
  *  the mark strictly (`_as_the_deployment`): the grants below already cover both reads. */
 const DEFAULT_GUARD_PARTITION = 'SLUG#default';
-const DEFAULT_GUARD_ATTRIBUTES = ['pk', 'sk', 'workspace_id'] as const;
+const DEFAULT_GUARD_ATTRIBUTES = ['pk', 'sk', 'workspace_id', 'status'] as const;  // voc-eval break
 /** M3's mark in voc-workspaces and what the worker reads of it, where the deployment moved (workspace-resolution-
  * grants.ts `MIGRATION_MARK_PARTITION`, `MIGRATION_MARK_READ_ATTRIBUTES`, LOCKSTEP with lambda/shared/migration_mark.py):
  * 7.460.00, past the mark an erasure that stays the deployment's still reaches default's copies (`migrating_default`),
```

## Red

```
     × reads the default slug's guard for its workspace id only (7.345.00: the migration's default while it copies) 9ms
 Test Files  1 failed (1)
      Tests  1 failed | 49 skipped (50)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/processing-stack-retention.test.ts > voc-retention worker > reads the default slug's guard for its workspace id only (7.345.00: the migration's default while it copies)
AssertionError: expected [ [ 'dynamodb:GetItem', { …(4) } ] ] to strictly equal [ [ 'dynamodb:GetItem', { …(4) } ] ]
- Expected
+ Received
+           "status",
 ❯ lib/stacks/processing-stack-retention.test.ts:117:8
```

## Green

After `retention-worker.ts` was copied back and compared byte-identical, three runs:

```
 ✓ lib/stacks/processing-stack-retention.test.ts > voc-retention worker > reads the default slug's guard for its workspace id only (7.345.00: the migration's default while it copies) 10ms
 Test Files  1 passed (1)
      Tests  1 passed | 49 skipped (50)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/processing-stack-retention.test.ts > voc-retention worker > reads the default slug's guard for its workspace id only (7.345.00: the migration's default while it copies) 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 49 skipped (50)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/processing-stack-retention.test.ts > voc-retention worker > reads the default slug's guard for its workspace id only (7.345.00: the migration's default while it copies) 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 49 skipped (50)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

## Reasons

The worker's reads policy names the guard's three attributes only: CDK's own synth of the stack, nothing mocked. Red on the break at its own assertion; green 3/3. Re-recorded at train 28 (its line moved with 7.462.00's retention policy), first judged for voc-eval at train 27.
- **Re-recorded** by voc-eval3/1: train 30's frozen sha (5a86bab0d) with voc-mp-k's landing fix staged (tree ad970e4a): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 31's frozen sha (698db5706) with voc-lead's landing fixes staged (tree 25b4f4f7): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change and the landing fix (shared/workspace_deletes.py) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 41 (at e95dcaafd): a later carry (7.539.00) edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (train 47's (A): M3-2's conftest moved its digest, and the carry that took it was reverted): the Break above, applied again, and its Red and Green are that run's, in a scratch tree equal to 688a5a0a4.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.345.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 2dbe9b42 at 0cee5f603 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's 7.610.00 at 4eb4d7caf with voc-mp-g's sk fix applied (unstaged): the fix edited this test's file (its participants index pin), which moved its digest. The Break is the earlier verdict's own; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.618.00-2 (at 0923098b3, tree 85788b6a): train 7.618.00-2 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
