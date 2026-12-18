---
item: 7.240.00
test: voc-datalake/lib/stacks/api-stack-engagement.test.ts::voc-engagement-api IAM > only GetItems the workspaces table, for the workspace a write names (the refusal before the flip)
digest: 09dc4549c9244241612797df496d5e46e6ab8bc1e484bcfc284830e0a3f309b8
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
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

Before the flip, a workspace other than default says it still shows and writes the deployment's data (`GET /me/workspaces/current` `deployment_shared`), the pages that do show a note naming the workspace, and the writes that would land in the deployment's shared rows (a project's create, a Promote, a new list, adding or linking people) are refused there first with a 400 that says why (`shared_until_switched_on`).

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/api-stack-engagement.test.ts -t '^voc-engagement-api IAM > only GetItems the workspaces table, for the workspace a write names \(the refusal before the flip\)$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

## Break

(Refitted to the code as it is now, the same rule: the engagement API given the workspaces table's whole read (Query and Scan).) The engagement API may Query and Scan the workspaces table.

```diff
diff --git a/voc-datalake/lib/stacks/api-participants-lambda.ts b/voc-datalake/lib/stacks/api-participants-lambda.ts
--- a/voc-datalake/lib/stacks/api-participants-lambda.ts
+++ b/voc-datalake/lib/stacks/api-participants-lambda.ts
@@ -64,7 +64,7 @@
   // the deployment's writes here are refused, and default's (the boards' and the enrichment's in a workspace since
   // 7.455.00 and 7.493.00); one-click unsubscribe never is (an opt-out, lambda/shared/deployment_freeze_routes.py
   // REMOVES_ACCESS).
-  const workspaceEnv = grantWorkspaceMembershipReads(ctx.props.workspacesTable, role);
+  ctx.props.workspacesTable.grantReadData(role); const workspaceEnv = { WORKSPACES_TABLE: ctx.props.workspacesTable.tableName };
   // A workspace's public board page (7.514.00, lambda/shared/workspace_routing.py route_workspace_slug): the slug's
   // guard, projected, then the workspace's status, which the membership reads' projections already cover.
   grantWorkspaceSlugGuardRead(role, ctx.props.workspacesTable);
```

## Red

```
 ❯ lib/stacks/api-stack-engagement.test.ts (24 tests | 1 failed | 23 skipped) 1922ms
   ❯ voc-engagement-api IAM (8)
     × only GetItems the workspaces table, for the workspace a write names (the refusal before the flip) 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 23 skipped (24)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/api-stack-engagement.test.ts > voc-engagement-api IAM > only GetItems the workspaces table, for the workspace a write names (the refusal before the flip)
AssertionError: expected [ 'dynamodb:BatchGetItem', …(7) ] to strictly equal [ 'dynamodb:GetItem' ]
- Expected
+ Received
+   "dynamodb:BatchGetItem",
+   "dynamodb:ConditionCheckItem",
+   "dynamodb:DescribeTable",
+   "dynamodb:GetRecords",
+   "dynamodb:GetShardIterator",
+   "dynamodb:Query",
+   "dynamodb:Scan",
 ❯ lib/stacks/api-stack-engagement.test.ts:121:64
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/api-stack-engagement.test.ts > voc-engagement-api IAM > only GetItems the workspaces table, for the workspace a write names (the refusal before the flip) 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 23 skipped (24)
```

```
 ✓ lib/stacks/api-stack-engagement.test.ts > voc-engagement-api IAM > only GetItems the workspaces table, for the workspace a write names (the refusal before the flip) 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 23 skipped (24)
```

```
 ✓ lib/stacks/api-stack-engagement.test.ts > voc-engagement-api IAM > only GetItems the workspaces table, for the workspace a write names (the refusal before the flip) 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 23 skipped (24)
```

## Reasons

- **Tests the item.** Only GetItems the workspaces table, for the workspace a write names (the refusal before the flip).
- **Real path.** The real routes, dialogs and hooks (participants routes over the suite's moto world; Projects, Agents and the assistant's executors over their mocked API; the CDK stack synthesised); nothing of the refusal under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the engagement API may Query and Scan the workspaces table), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c), for its own evaluator, whose session was unreachable: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change moved the digest; the test unchanged, its Break refitted (the same changed lines; their context moved); taken for voc-eval (voc-lead's 19:0x: train 37's moved entries are voc-eval3's). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4): not carried by m3-2-freeze, and its Break's context had moved; the test unchanged, its Break refitted by hand to the same changed line. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 739adfa8 at ab80989d4d0395ad4675c7ef541dc4a7164ec3b7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 23:01 split of 7.613.00's records at ab80989d4 (the CDK synth support moved).
