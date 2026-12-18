---
item: 7.405.00
test: voc-datalake/lib/stacks/scheduled-run-records.test.ts::VocProcessingStack: the scheduled jobs record their deployment runs > cost_rollup puts its run row in voc-aggregates, and writes nothing of voc-workspaces
digest: d2b4f71751ccf0248e5662d8e60490d9e3f1690d2642e32980c1120d5fb9756b
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-k/author
sha: ab80989d4d0395ad4675c7ef541dc4a7164ec3b7
tree: 739adfa8932896736a58025e101c269a2d8b668b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M1 item 6, part 1: six scheduled jobs record their runs, so the migration can see one already under way when its freeze lands.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/scheduled-run-records.test.ts -t '^VocProcessingStack: the scheduled jobs record their deployment runs > cost_rollup puts its run row in voc-aggregates, and writes nothing of voc-workspaces$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose `voc-datalake` was made equal to train 16's frozen tip (the `tree` above), recorded at 43aa2230c.

## Break

The cost rollup's role gets no put of its run row.

```diff
diff --git a/voc-datalake/lib/stacks/cost-rollup-worker.ts b/voc-datalake/lib/stacks/cost-rollup-worker.ts
--- a/voc-datalake/lib/stacks/cost-rollup-worker.ts
+++ b/voc-datalake/lib/stacks/cost-rollup-worker.ts
@@ -83,7 +83,6 @@
       // kept DEPLOYMENT#COST, so no mark read (handler.py `handle_event`, 7.581.00); the run is recorded first and
       // ended after (handler.py `lambda_handler`, shared/scheduled_runs.py).
       grantMigrationFreezeRead(role, props.workspacesTable);
-      grantScheduledRunRecord(role, props.aggregatesTable);
     },
     environment: {
       AGGREGATES_TABLE: props.aggregatesTable.tableName,
```

## Red

```
 ❯ lib/stacks/scheduled-run-records.test.ts (7 tests | 1 failed | 6 skipped) 787ms
   ❯ VocProcessingStack: the scheduled jobs record their deployment runs (7)
     × cost_rollup puts its run row in voc-aggregates, and writes nothing of voc-workspaces 9ms
 Test Files  1 failed (1)
      Tests  1 failed | 6 skipped (7)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/scheduled-run-records.test.ts > VocProcessingStack: the scheduled jobs record their deployment runs > cost_rollup puts its run row in voc-aggregates, and writes nothing of voc-workspaces
AssertionError: expected [] to strictly equal [ { …(2) } ]
- Expected
+ Received
- [
-   {
-     "actions": [
-       "dynamodb:PutItem",
-     ],
-     "condition": {
-       "ForAllValues:StringEquals": {
-         "dynamodb:Attributes": [
-           "pk",
-           "sk",
-           "job",
-           "started_at",
-           "ends_by",
-           "ended_at",
-           "ttl",
-           "waiting_since",
-         ],
-       },
-       "ForAllValues:StringLike": {
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/scheduled-run-records.test.ts > VocProcessingStack: the scheduled jobs record their deployment runs > cost_rollup puts its run row in voc-aggregates, and writes nothing of voc-workspaces 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

```
 ✓ lib/stacks/scheduled-run-records.test.ts > VocProcessingStack: the scheduled jobs record their deployment runs > cost_rollup puts its run row in voc-aggregates, and writes nothing of voc-workspaces 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

```
 ✓ lib/stacks/scheduled-run-records.test.ts > VocProcessingStack: the scheduled jobs record their deployment runs > cost_rollup puts its run row in voc-aggregates, and writes nothing of voc-workspaces 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

## Reasons

- **Tests the item.** Cost_rollup puts its run row in voc-aggregates, and writes nothing of voc-workspaces.
- **Real path.** The real CDK stacks synthesised (`lib/stacks/`), the template's IAM statements read as deployed; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the cost rollup's role gets no put of its run row), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval2/1 on tree 739adfa8 at ab80989d4d0395ad4675c7ef541dc4a7164ec3b7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 23:01 split of 7.613.00's records at ab80989d4 (the CDK synth support moved).
