---
item: 7.405.00
test: voc-datalake/lib/stacks/scheduled-run-records.test.ts::VocProcessingStack: the scheduled jobs record their deployment runs > cost_rollup puts its run row in voc-aggregates, and writes nothing of voc-workspaces
digest: a47307bbcd079137082ec080ff46ed51ddfe681c3adc13c2b8f67379523ad631
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k/author
sha: 3be05141f
tree: 18f39ddace977cf0a5db1600c734ace68f01ac34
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
     × cost_rollup puts its run row in voc-aggregates, and writes nothing of voc-workspaces 9ms
 Test Files  1 failed (1)
      Tests  1 failed | 6 skipped (7)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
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
-         "dynamodb:LeadingKeys": [
-           "MIGRATION#job_runs",
-         ],
-       },
-       "StringEqualsIfExists": {
-         "dynamodb:ReturnValues": [
-           "NONE",
-         ],
-       },
-     },
-   },
- ]
+ []
```

## Green

After `cost-rollup-worker.ts` was copied back and compared byte-identical, three runs:

```
 ✓ lib/stacks/scheduled-run-records.test.ts > VocProcessingStack: the scheduled jobs record their deployment runs > cost_rollup puts its run row in voc-aggregates, and writes nothing of voc-workspaces 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/scheduled-run-records.test.ts > VocProcessingStack: the scheduled jobs record their deployment runs > cost_rollup puts its run row in voc-aggregates, and writes nothing of voc-workspaces 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/scheduled-run-records.test.ts > VocProcessingStack: the scheduled jobs record their deployment runs > cost_rollup puts its run row in voc-aggregates, and writes nothing of voc-workspaces 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

## Reasons

- **Tests the item.** Cost_rollup puts its run row in voc-aggregates, and writes nothing of voc-workspaces.
- **Real path.** The real CDK stacks synthesised (`lib/stacks/`), the template's IAM statements read as deployed; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the cost rollup's role gets no put of its run row), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/248 on voc-lead's train carry of voc-mp-d's run-row pair (at 3be05141f, tree 18f39dda): train carry of voc-mp-d's run-row pair edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
