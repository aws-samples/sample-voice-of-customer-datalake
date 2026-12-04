---
item: 7.233.00
test: voc-datalake/lib/stacks/plan-runtime.test.ts::voc-plan-step (VocProcessingStack) > checks a think step's workspace membership with one GetItem held to the role and status keys (B slice 1)
digest: f2f4329d9e23443d2b7559cfa97bed9eb1bb9bcd496f3a1d6afc509ff5742f0b
verdict: ACCEPT
evaluator: voc-eval/214
author: voc-mp-d/author
sha: b2146e06e
tree: ac537e10e538e37b326a8882b1ab6d0ed93c4ebb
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

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at b2146e06e, the carry's base.

## Break

The plan step's role reads the whole workspaces table (no key or attribute condition).

```diff
diff --git a/voc-datalake/lib/utils/workspace-resolution-grants.ts b/voc-datalake/lib/utils/workspace-resolution-grants.ts
--- a/voc-datalake/lib/utils/workspace-resolution-grants.ts
+++ b/voc-datalake/lib/utils/workspace-resolution-grants.ts
@@ -128,7 +128,8 @@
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

The failure is the test's own expectation, shown above.

## Green

After `workspace-resolution-grants.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ lib/stacks/plan-runtime.test.ts > voc-plan-step (VocProcessingStack) > checks a think step's workspace membership with one GetItem held to the role and status keys (B slice 1) 5ms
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
