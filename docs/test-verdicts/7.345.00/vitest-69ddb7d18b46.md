---
item: 7.345.00
test: voc-datalake/lib/stacks/processing-stack-retention.test.ts::voc-retention worker > reads the default slug's guard for its workspace id only (7.345.00: the migration's default while it copies)
digest: 57e178b8eee8ff8cb4ea3438e18f5d95c6a81e501360c336e71ac08f93317848
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: 1454d1a9e9bbe23222f9f3ae3040d3349f4086b5
tree: a272131cb28734abf6d7b950c1aa7d208d682370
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

The worker's grant on the default slug's guard names one more attribute than the workspace id it reads.

```diff
diff --git a/voc-datalake/lib/stacks/retention-worker.ts b/voc-datalake/lib/stacks/retention-worker.ts
--- a/voc-datalake/lib/stacks/retention-worker.ts
+++ b/voc-datalake/lib/stacks/retention-worker.ts
@@ -152,7 +152,7 @@
  *  lambda/shared/platform_workspaces.py `DEFAULT_GUARD_KEY` and `DEFAULT_GUARD_ATTRIBUTES`): 7.345.00, the migration's
  *  default while it is migrating, which an erasure that stays the deployment's reaches too (`migrating_default`). */
 const DEFAULT_GUARD_PARTITION = 'SLUG#default';
-const DEFAULT_GUARD_ATTRIBUTES = ['pk', 'sk', 'workspace_id'] as const;
+const DEFAULT_GUARD_ATTRIBUTES = ['pk', 'sk', 'workspace_id', 'status'] as const;
 /** The request partitions of voc-feature-requests (`FR#{id}`: META + its +1s), the only rows the worker re-keys. */
 const FEATURE_REQUEST_PARTITIONS = 'FR#*';
 /** The workspace partitions of voc-workspaces (`WS#{ws}`: META and the MEMBER# rows), the only rows it updates. */
```

## Red

The recorded break replayed on this tree:

```
 × lib/stacks/processing-stack-retention.test.ts > voc-retention worker > reads the default slug's guard for its workspace id only (7.345.00: the migration's default while it copies) 9ms
 Test Files  1 failed (1)
      Tests  1 failed | 45 skipped (46)
 FAIL  lib/stacks/processing-stack-retention.test.ts > voc-retention worker > reads the default slug's guard for its workspace id only (7.345.00: the migration's default while it copies)
AssertionError: expected [ [ 'dynamodb:GetItem', { …(4) } ] ] to strictly equal [ [ 'dynamodb:GetItem', { …(4) } ] ]
- Expected
+ Received
```

## Green

Three runs after restoring (byte-equal), one at a time.

```
 ✓ lib/stacks/processing-stack-retention.test.ts > voc-retention worker > reads the default slug's guard for its workspace id only (7.345.00: the migration's default while it copies) 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 45 skipped (46)
```

```
 ✓ lib/stacks/processing-stack-retention.test.ts > voc-retention worker > reads the default slug's guard for its workspace id only (7.345.00: the migration's default while it copies) 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 45 skipped (46)
```

```
 ✓ lib/stacks/processing-stack-retention.test.ts > voc-retention worker > reads the default slug's guard for its workspace id only (7.345.00: the migration's default while it copies) 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 45 skipped (46)
```

## Reasons

- **Tests the item.** Reads the default slug's guard for its workspace id only (7.345.00: the migration's default while it copies).
- **Real path.** The real retention worker's stack (`lib/stacks/retention-worker.ts`) synthesised in the suite's test app; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the worker's grant on the default slug's guard names one more attribute than the workspace id it reads), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 11's frozen 1454d1a9e (its carries edited this test's file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
