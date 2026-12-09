---
item: 7.345.00
test: voc-datalake/lib/stacks/processing-stack-retention.test.ts::voc-retention worker > reads the default slug's guard for its workspace id only (7.345.00: the migration's default while it copies)
digest: c5432569ed5581d9f30e28851073df3b0c7ddad7e678659e0e90b580919101b4
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: 418943abe41baf53e2009c5e060f9aa5ea1e2d12
tree: 1dfa638498d0800f6fb9442287ce94c6e669bf9c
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

In `voc-datalake/lib/stacks/retention-worker.ts`, the default slug's guard is read with `status` too (`DEFAULT_GUARD_ATTRIBUTES` gains it): the recorded break, refitted on its line at train 28's frozen sha (f8fa1920e) with voc-lead's four landing fixes staged (tree b769940a); restored and checked.

```diff
diff --git a/voc-datalake/lib/stacks/retention-worker.ts b/voc-datalake/lib/stacks/retention-worker.ts
index a96e374b2..891c4c06a 100644
--- a/voc-datalake/lib/stacks/retention-worker.ts
+++ b/voc-datalake/lib/stacks/retention-worker.ts
@@ -168,7 +168,7 @@ import {
  *  default while it is migrating, and since 7.460.00 once M3's mark names it while the freeze row stands, which an
  *  erasure that stays the deployment's reaches too (`migrating_default`). */
 const DEFAULT_GUARD_PARTITION = 'SLUG#default';
-const DEFAULT_GUARD_ATTRIBUTES = ['pk', 'sk', 'workspace_id'] as const;
+const DEFAULT_GUARD_ATTRIBUTES = ['pk', 'sk', 'workspace_id', 'status'] as const;  // voc-eval3 break
 /** M3's mark in voc-workspaces and what the worker reads of it, where the deployment moved (workspace-resolution-
  * grants.ts `MIGRATION_MARK_PARTITION`, `MIGRATION_MARK_READ_ATTRIBUTES`, LOCKSTEP with lambda/shared/migration_mark.py):
  * 7.460.00, past the mark an erasure that stays the deployment's still reaches default's copies (`migrating_default`),
```

## Red

The recorded break replayed on this tree:

```
 × lib/stacks/processing-stack-retention.test.ts > voc-retention worker > reads the default slug's guard for its workspace id only (7.345.00: the migration's default while it copies) 9ms
 Test Files  1 failed (1)
      Tests  1 failed | 48 skipped (49)
 FAIL  lib/stacks/processing-stack-retention.test.ts > voc-retention worker > reads the default slug's guard for its workspace id only (7.345.00: the migration's default while it copies)
AssertionError: expected [ [ 'dynamodb:GetItem', { …(4) } ] ] to strictly equal [ [ 'dynamodb:GetItem', { …(4) } ] ]
- Expected
+ Received
```

## Green

Three runs after restoring (byte-equal), one at a time.

```
 ✓ lib/stacks/processing-stack-retention.test.ts > voc-retention worker > reads the default slug's guard for its workspace id only (7.345.00: the migration's default while it copies) 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 48 skipped (49)
```

```
 ✓ lib/stacks/processing-stack-retention.test.ts > voc-retention worker > reads the default slug's guard for its workspace id only (7.345.00: the migration's default while it copies) 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 48 skipped (49)
```

```
 ✓ lib/stacks/processing-stack-retention.test.ts > voc-retention worker > reads the default slug's guard for its workspace id only (7.345.00: the migration's default while it copies) 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 48 skipped (49)
```

## Reasons

The worker's reads policy names the guard's three attributes only: CDK's own synth of the stack, nothing mocked. Red on the break at its own assertion; green 3/3. Re-recorded at train 28 (its line moved with 7.462.00's retention policy), first judged for voc-eval at train 27.
- **Re-recorded** by voc-eval3/1: train 30's frozen sha (5a86bab0d) with voc-mp-k's landing fix staged (tree ad970e4a): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 31's frozen sha (698db5706) with voc-lead's landing fixes staged (tree 25b4f4f7): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
