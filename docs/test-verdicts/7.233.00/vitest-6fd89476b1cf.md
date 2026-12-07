---
item: 7.233.00
test: voc-datalake/lib/stacks/plan-runtime.test.ts::voc-plan-step (VocProcessingStack) > checks a think step's workspace membership with one GetItem held to the role and status keys (B slice 1)
digest: 20558bb97fe18a40331067151b496f5849cf2062cc5bae0e0e24383b2d8db23e
verdict: ACCEPT
evaluator: voc-eval/246
author: voc-mp-d/author
sha: aa999a39c
tree: 0f0f4670ad245fb1b989da50be88b4141ed23e6e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

voc-plan-step's reads of the workspaces table: one GetItem held to the role and status keys, and one held to pk, sk and slug (re-recorded on 7.291.00's carry: the test file moved with the plan step's nodejs24.x, and the break is on the same rule at the grants' new place).

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/plan-runtime.test.ts -t '^voc-plan-step \(VocProcessingStack\) > checks a think step'"'"'s workspace membership with one GetItem held to the role and status keys \(B slice 1\)$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

## Break

The plan step's role reads the whole workspaces table (no key or attribute condition).

```diff
diff --git a/voc-datalake/lib/utils/workspace-resolution-grants.ts b/voc-datalake/lib/utils/workspace-resolution-grants.ts
--- a/voc-datalake/lib/utils/workspace-resolution-grants.ts
+++ b/voc-datalake/lib/utils/workspace-resolution-grants.ts
@@ -138,7 +138,8 @@
  *  `WORKSPACES_TABLE`. */
 export function grantWorkspaceSharingReads(workspacesTable: dynamodb.ITable, role: iam.IRole): Record<string, string> {
   grantWorkspaceAttributeRead(role, workspacesTable, WORKSPACE_SLUG_ATTRIBUTES);
-  return grantWorkspaceRoleAndStatusReads(workspacesTable, role);
+  workspacesTable.grantReadData(role);
+  return { WORKSPACES_TABLE: workspacesTable.tableName };
 }
 
 /** Grants `role` the workspace resolution's reads and its audit row; returns the Lambda's `WORKSPACES_TABLE`. */
```

## Red

```
     × checks a think step's workspace membership with one GetItem held to the role and status keys (B slice 1) 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 11 skipped (12)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/plan-runtime.test.ts > voc-plan-step (VocProcessingStack) > checks a think step's workspace membership with one GetItem held to the role and status keys (B slice 1)
AssertionError: expected [ { Action: [ …(6) ], …(1) }, …(1) ] to strictly equal [ Array(1) ]
- Expected
+ Received
-     "Action": "dynamodb:GetItem",
-     "Condition": {
-       "ForAllValues:StringEquals": {
-         "dynamodb:Attributes": [
-           "pk",
-           "sk",
-           "role",
-           "status",
-         ],
-       },
-       "ForAllValues:StringLike": {
-         "dynamodb:LeadingKeys": [
-           "WS#*",
+     "Action": [
+       "dynamodb:BatchGetItem",
+       "dynamodb:Query",
+       "dynamodb:GetItem",
+       "dynamodb:Scan",
+       "dynamodb:ConditionCheckItem",
+       "dynamodb:DescribeTable",
+     "Resource": [
+       {
+         "Fn::ImportValue": "TestDeps:ExportsOutputFnGetAttWorkspaces72022D37Arn7DCD80D2",
-       "Null": {
-         "dynamodb:Attributes": "false",
+       {
+         "Fn::Join": [
+           "",
+           [
+             {
+               "Fn::ImportValue": "TestDeps:ExportsOutputFnGetAttWorkspaces72022D37Arn7DCD80D2",
```

## Green

After the file was copied back and compared byte-identical:

```
✓ lib/stacks/plan-runtime.test.ts > voc-plan-step (VocProcessingStack) > checks a think step's workspace membership with one GetItem held to the role and status keys (B slice 1) 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
✓ lib/stacks/plan-runtime.test.ts > voc-plan-step (VocProcessingStack) > checks a think step's workspace membership with one GetItem held to the role and status keys (B slice 1) 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
✓ lib/stacks/plan-runtime.test.ts > voc-plan-step (VocProcessingStack) > checks a think step's workspace membership with one GetItem held to the role and status keys (B slice 1) 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

- **Tests the item.** Checks a think step's workspace membership with one GetItem held to the role and status keys (B slice 1).
- **Real path.** The real plan step (`plan-step/deployment-shared.ts`) through runPlanStep and the real sharing read, and the CDK stack synthesised; nothing of the refusal under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the plan step's role reads the whole workspaces table (no key or attribute condition)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval2/1 on tree 6d50bd37 at 3a35cad73 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 11's frozen 1454d1a9e (its carries edited this test's file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval/246 on voc-lead's train 17 (at aa999a39c, 7.407.00 staged), for its own evaluator (voc-eval3), as the lead routed train 17's records: 7.407.00 moved the pin to Node 26.13.1, which edited this test's file and moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's.
