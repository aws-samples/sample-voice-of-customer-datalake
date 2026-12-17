---
item: 7.581.00
test: voc-datalake/lib/stacks/cost-rollup-worker.test.ts::the voc-cost-rollup job > reads the migration's freeze row alone, never the cut-over's mark (7.581.00: DEPLOYMENT#COST is kept)
digest: 7377ae72f647116f082dcc7b9f18c50144f5f83c666609855fed81f43f57a33b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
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

The route split's slice C1 (7.581.00, voc-mp-d's working 7.598.00; docs/multi-workspace.md (e4), "The scheduled jobs"): after the cut-over's mark, every scheduled job leaves the deployment's branch, not only while frozen (the ingestion ticks, Radar, the memory scanner and retention, the brief dispatch, the heartbeat, the adoption rollup), through `shared/migration_mark.deployment_branch_closed` (the freeze, then the mark, uncached; any mark row is moved; a failed read raises); each role reads the mark; the cost rollup reads the freeze alone and keeps writing `DEPLOYMENT#COST`; the heartbeat's default pass runs only in the workspace the mark names.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/cost-rollup-worker.test.ts -t '^the voc-cost-rollup job > reads the migration'"'"'s freeze row alone, never the cut-over'"'"'s mark \(7\.581\.00: DEPLOYMENT#COST is kept\)$'
```

Run from the root of a scratch tree whose files were made equal to voc-lead's train 57 (0ed0a38e1, tree 11802946e), the
gate's own pinned command; pre-judged GO at bdcec3cc8 (voc-eval2's 02:17), judged again here.

## Break

The cost rollup role gets the mark GetItem it must not have, written inline as the same statement grantMigrationMarkRead builds, because that function is not imported in this file and iam is. In the scratch tree:.

```diff
diff --git a/voc-datalake/lib/stacks/cost-rollup-worker.ts b/voc-datalake/lib/stacks/cost-rollup-worker.ts
--- a/voc-datalake/lib/stacks/cost-rollup-worker.ts
+++ b/voc-datalake/lib/stacks/cost-rollup-worker.ts
@@ -83,6 +83,7 @@
       // kept DEPLOYMENT#COST, so no mark read (handler.py `handle_event`, 7.581.00); the run is recorded first and
       // ended after (handler.py `lambda_handler`, shared/scheduled_runs.py).
       grantMigrationFreezeRead(role, props.workspacesTable);
+      role.addToPrincipalPolicy(new iam.PolicyStatement({ actions: ['dynamodb:GetItem'], resources: [props.workspacesTable.tableArn], conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['MIGRATION#mark'] }, 'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'migrated_to'] }, StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' }, Null: { 'dynamodb:Attributes': 'false' } } })); // voc-eval2 break
       grantScheduledRunRecord(role, props.aggregatesTable);
     },
     environment: {
```

## Red

```
     × reads the migration's freeze row alone, never the cut-over's mark (7.581.00: DEPLOYMENT#COST is kept) 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 7 skipped (8)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/cost-rollup-worker.test.ts > the voc-cost-rollup job > reads the migration's freeze row alone, never the cut-over's mark (7.581.00: DEPLOYMENT#COST is kept)
AssertionError: expected [ { …(4) }, { …(4) }, { …(4) } ] to not deep equally contain { …(4) }
- Expected:
+ Received:
 ❯ lib/stacks/cost-rollup-worker.test.ts:101:28
```

## Green

After `cost-rollup-worker.ts` was copied back and compared byte-identical, three runs:

```
 ✓ lib/stacks/cost-rollup-worker.test.ts > the voc-cost-rollup job > reads the migration's freeze row alone, never the cut-over's mark (7.581.00: DEPLOYMENT#COST is kept) 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/cost-rollup-worker.test.ts > the voc-cost-rollup job > reads the migration's freeze row alone, never the cut-over's mark (7.581.00: DEPLOYMENT#COST is kept) 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/cost-rollup-worker.test.ts > the voc-cost-rollup job > reads the migration's freeze row alone, never the cut-over's mark (7.581.00: DEPLOYMENT#COST is kept) 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

## Reasons

- **tests_item**: the test pins one of C1's rules, the one the break above breaks.
- **real_path**: it drives the product's own code (cost-rollup-worker.ts) with only its store, clock or clients faked
  by the test's own fakes (moto where it reads a table); what it asserts is that code's answer.
- **fails_on_break**: with the break above (a break of the rule) it fails at its own assertion: expect(conditions).not.toContainEqual(MIGRATION_MARK_READ_CONDITION) fails because the role's GetItem conditions now include the mark condition (the freeze toContainEqual before it still passes).
- **not_tautology**: the expected values are the test's literals or the server's own constants; the break changes only
  the product lines above.
- **stable_3x**: three green runs alone on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval/248 on voc-lead's train carry of voc-mp-d's run-row pair (at 3be05141f, tree 18f39dda), for its own evaluator, voc-eval2: train carry of voc-mp-d's run-row pair edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
