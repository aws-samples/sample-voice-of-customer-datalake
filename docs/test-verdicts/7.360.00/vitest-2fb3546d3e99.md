---
item: 7.360.00
test: voc-datalake/lib/stacks/api-stack-lambda-iam.test.ts::ProjectsLambdaRole claims a workspace pin form's lookup row > puts and reads FORM#pf_<16> rows only, deletes none, from a policy of its own attached to the role
digest: 837658fa888d165f2af3a770e7f9749e1f028204561a259155a95a445a4ccdc3
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: d53a7e6e4b7c8f6ae8d7067422b56c480b34231c
tree: cc35160879bad4b2a50d9ba8cf61feb65ad8fd63
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The projects API may claim a workspace prototype's pin form lookup row (3h-S7, the owner's option 1, decided as recommended while the owner slept): a customer-managed PinFormLookupPolicy on ProjectsLambdaRole with a key-scoped PutItem and a GetItem on voc-workspaces' FORM#pf_ plus 16 ?, on the table's ARN, and no delete; the audit-row guard names it an AUDIT#WS#* writer; WORKSPACE_WRITERS lists it; the stack's resource headroom goes 75 to 74. No behaviour change with RESOLVE off.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/api-stack-lambda-iam.test.ts -t '^ProjectsLambdaRole claims a workspace pin form'"'"'s lookup row > puts and reads FORM#pf_<16> rows only, deletes none, from a policy of its own attached to the role$'
```

Every run below is this command with `--reporter=verbose` appended: vitest's default reporter prints no line for a
fast passing test when its output is not a terminal, and the verbose one prints each test's line; it changes nothing
of what runs. The red run is the test files' whole run on the break (the same suite, no `-t`).

## Break

The lookup policy's PutItem dropped: its key-scoped write statement in `lib/stacks/api-projects-lambda.ts` `pinFormLookupPolicy` made a GetItem, so the role could read the row but never claim it. In my scratch tree at the carry sha (d53a7e6e4, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lib/stacks/api-projects-lambda.ts b/voc-datalake/lib/stacks/api-projects-lambda.ts
index 0a6a3e6ce..83af359ae 100644
--- a/voc-datalake/lib/stacks/api-projects-lambda.ts
+++ b/voc-datalake/lib/stacks/api-projects-lambda.ts
@@ -52,7 +52,7 @@ function pinFormLookupPolicy(ctx: ApiStackContext): iam.ManagedPolicy {
   return new iam.ManagedPolicy(ctx.stack, PIN_FORM_LOOKUP_POLICY_ID, {
     description: 'The projects API: a workspace prototype pin form\'s lookup row in the workspaces table (put and get, no delete)',
     statements: [
-      keyScopedWriteStatement(workspacesTable, ['PutItem'], [PIN_FORM_LOOKUP_PARTITION]),
+      keyScopedWriteStatement(workspacesTable, ['GetItem'], [PIN_FORM_LOOKUP_PARTITION]),
       new iam.PolicyStatement({
         actions: ['dynamodb:GetItem'], resources: [workspacesTable.tableArn],
         conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [PIN_FORM_LOOKUP_PARTITION] } },
```

## Red

The test files run on this break (1 of 107 red, this one); its failure, at its own expectation:

```
 FAIL  lib/stacks/api-stack-lambda-iam.test.ts > ProjectsLambdaRole claims a workspace pin form's lookup row > puts and reads FORM#pf_<16> rows only, deletes none, from a policy of its own attached to the role
AssertionError: expected [ { …(3) } ] to strictly equal [ { …(3) }, { …(3) } ]

- Expected
+ Received

@@ -1,23 +1,8 @@
  [
    {
      "actions": [
-       "dynamodb:PutItem",
-     ],
-     "condition": {
-       "ForAllValues:StringLike": {
-         "dynamodb:LeadingKeys": [
-           "FORM#pf_????????????????",
-         ],
-       },
-     },
-     "resource": {
-       "Fn::ImportValue": "TestDeps:ExportsOutputFnGetAttWorkspaces72022D37Arn7DCD80D2",
-     },
-   },
-   {
-     "actions": [
        "dynamodb:GetItem",
      ],
      "condition": {
        "ForAllValues:StringLike": {
          "dynamodb:LeadingKeys": [

 ❯ lib/stacks/api-stack-lambda-iam.test.ts:376:20
    374|     // The workspaces table itself, never `*`, another table or an ind…
    375|     const workspacesTable = { 'Fn::ImportValue': expect.stringMatching…
    376|     expect(allows).toStrictEqual([
       |                    ^
    377|       { actions: ['dynamodb:PutItem'], resource: workspacesTable, cond…
    378|       { actions: ['dynamodb:GetItem'], resource: workspacesTable, cond…


 Test Files  3 failed (3)
      Tests  1 failed | 106 passed (107)
```

## Green

Three runs of the command above after restoring the file (byte-equal), one at a time (Node 22.23.4 on this machine's
PATH; the engines pin asks for 24, which only the session's shim provides).

```
 ✓ lib/stacks/api-stack-lambda-iam.test.ts > ProjectsLambdaRole claims a workspace pin form's lookup row > puts and reads FORM#pf_<16> rows only, deletes none, from a policy of its own attached to the role 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 106 skipped (107)
```

```
 ✓ lib/stacks/api-stack-lambda-iam.test.ts > ProjectsLambdaRole claims a workspace pin form's lookup row > puts and reads FORM#pf_<16> rows only, deletes none, from a policy of its own attached to the role 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 106 skipped (107)
```

```
 ✓ lib/stacks/api-stack-lambda-iam.test.ts > ProjectsLambdaRole claims a workspace pin form's lookup row > puts and reads FORM#pf_<16> rows only, deletes none, from a policy of its own attached to the role 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 106 skipped (107)
```

## Reasons

The synthesized VocApiStack is read as deployed. The test asserts that ProjectsLambdaRole's managed PinFormLookupPolicy holds exactly a PutItem and a GetItem on the workspaces table's ARN, each held to `dynamodb:LeadingKeys` `FORM#pf_` plus 16 `?`, with no delete, that it is attached to the role, and that nothing of voc-workspaces sits inline. Its expected actions and keys are its own literals. Red on this break: the policy no longer allows the put, so a workspace prototype's save could not claim its pin form's lookup row once RESOLVE is on. The same test is also red with the key widened to `FORM#*` (G2), a DeleteItem added (G3) and the policy left unattached (G4), each run at d53a7e6e4. (Plumbing: nothing runs with RESOLVE off.)
