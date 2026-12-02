---
item: 7.233.00
test: voc-datalake/lib/stacks/plan-runtime.test.ts::voc-plan-step (VocProcessingStack) > checks a think step's workspace membership with one GetItem held to the role and status keys (B slice 1)
digest: cce2a91cfd9b5272e00f7543ce271776fc1c5dc2b64b50e7d32d34335b16190b
verdict: ACCEPT
evaluator: voc-eval/141
author: voc-mp-d/author
sha: 4554281b7
tree: 384e63114e3e9f45438a7bcb01c8819bb9ca853c
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

In a workspace the assistant's `search_feedback` and `get_source_run` read that workspace's own rows (`WS#{ws}#DATE#…`, `WS#{ws}#FEEDBACK#…`, `WS#{ws}#SOURCE_RUN#…`), only for a caller verified a member of it: in the chat the run's session owner, in a plan step the approver's membership checked when a read tool first asks. A named workspace nobody verified, a platform admin who is not a member too, is refused and reads nothing; with no workspace named the deployment's rows are read as before. The keys match shared/'s builders (one cases file for both runtimes), and the plan-step role's workspace read is one GetItem held to `WS#*` and pk, sk, role and status.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/plan-runtime.test.ts -t '^voc-plan-step \(VocProcessingStack\) > checks a think step'"'"'s workspace membership with one GetItem held to the role and status keys \(B slice 1\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `schemas` were made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 4554281b7, the carry's base.

## Break

The plan-step role reads the whole workspaces table (no key or attribute condition).

```diff
diff --git a/voc-datalake/lib/stacks/plan-step-lambda.ts b/voc-datalake/lib/stacks/plan-step-lambda.ts
--- a/voc-datalake/lib/stacks/plan-step-lambda.ts
+++ b/voc-datalake/lib/stacks/plan-step-lambda.ts
@@ -85,7 +85,8 @@
   feedbackTable.grantReadData(role);
   // The approver's MEMBER# row and the workspace's META status, held to pk, sk, role and status: the chat's own read
   // (session/workspace-member.ts), so search_feedback and get_source_run read a workspace's rows only for a member.
-  const workspaceEnv = grantWorkspaceRoleAndStatusReads(workspacesTable, role);
+  workspacesTable.grantReadData(role);
+  const workspaceEnv = { WORKSPACES_TABLE: workspacesTable.tableName };
   kmsKey.grantDecrypt(role);
   grantClaudeModels(role, 'stream');
   const delegates = Object.fromEntries(
```

## Red

```
     × checks a think step's workspace membership with one GetItem held to the role and status keys (B slice 1) 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 10 skipped (11)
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

After `plan-step-lambda.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ lib/stacks/plan-runtime.test.ts > voc-plan-step (VocProcessingStack) > checks a think step's workspace membership with one GetItem held to the role and status keys (B slice 1) 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

```
 ✓ lib/stacks/plan-runtime.test.ts > voc-plan-step (VocProcessingStack) > checks a think step's workspace membership with one GetItem held to the role and status keys (B slice 1) 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

```
 ✓ lib/stacks/plan-runtime.test.ts > voc-plan-step (VocProcessingStack) > checks a think step's workspace membership with one GetItem held to the role and status keys (B slice 1) 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

## Reasons

- **Tests the item.** Checks a think step's workspace membership with one GetItem held to the role and status keys (B slice 1).
- **Real path.** The real stack synthesised by CDK's assertions (`Template.fromStack`), the plan-step role's policies as written.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the plan-step role reads the whole workspaces table (no key or attribute condition)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
