---
item: 7.345.00
test: voc-datalake/lib/stacks/processing-stack-retention.test.ts::voc-retention worker > reads the default slug's guard for its workspace id only (7.345.00: the migration's default while it copies)
digest: 9fe30e9f7a32d2e5661e6f74d19875ae2316e8efe86abb10360faac63a38a976
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: a38210c7d30065b31094f17136ad139c8763f80a
tree: 605ae7140e74d9c89ba9cd85af09c48d987d4b60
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
@@ -162,7 +162,7 @@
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
 × lib/stacks/processing-stack-retention.test.ts > voc-retention worker > reads the default slug's guard for its workspace id only (7.345.00: the migration's default while it copies) 21ms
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
 ✓ lib/stacks/processing-stack-retention.test.ts > voc-retention worker > reads the default slug's guard for its workspace id only (7.345.00: the migration's default while it copies) 29ms
 Test Files  1 passed (1)
      Tests  1 passed | 48 skipped (49)
```

```
 ✓ lib/stacks/processing-stack-retention.test.ts > voc-retention worker > reads the default slug's guard for its workspace id only (7.345.00: the migration's default while it copies) 18ms
 Test Files  1 passed (1)
      Tests  1 passed | 48 skipped (49)
```

```
 ✓ lib/stacks/processing-stack-retention.test.ts > voc-retention worker > reads the default slug's guard for its workspace id only (7.345.00: the migration's default while it copies) 10ms
 Test Files  1 passed (1)
      Tests  1 passed | 48 skipped (49)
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
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c), for its own evaluator (voc-eval3), at the Mac's 20:57 split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 27 (at a38210c7d): a later carry edited this test's file or its chain, which moved its digest. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 27's frozen sha (a38210c7d) with voc-mp-j's landing fix staged (tree 605ae714), taken for voc-eval (its session gone; voc-lead's ask): the entry moved with the landing fix's edits to the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
