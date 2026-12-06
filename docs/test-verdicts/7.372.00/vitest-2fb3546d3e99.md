---
item: 7.372.00
test: voc-datalake/lib/stacks/api-stack-lambda-iam.test.ts::ProjectsLambdaRole claims a workspace pin form's lookup row > puts and reads FORM#pf_<16> rows only, deletes none, from a policy of its own attached to the role
digest: 6f52c1a8f937ff0c74516d8c7ef3303db5da7583116b5e5c901a3b9d0ab16e2c
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 6aea60dc27e9221ffe66262a893c7d8ee548f02f
tree: b426de21797f88623dae38c464adb8a26f144653
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The pin form lookup grant's put, held to the routing fields (3h-S7, a follow-up to 7.360.00 from its landing).

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/api-stack-lambda-iam.test.ts -t '^ProjectsLambdaRole claims a workspace pin form'"'"'s lookup row > puts and reads FORM#pf_<16> rows only, deletes none, from a policy of its own attached to the role$'
```

Every run below is this command with `--reporter=verbose` appended: vitest's default reporter prints no line for a
fast passing test when its output is not a terminal, and the verbose one prints each test's line; it changes nothing
of what runs. The red run is the test files' whole run on the break (the same suite, no `-t`).

## Break

The lookup policy's put is no longer held to its attributes: `keyScopedWriteStatement`'s attributes argument made `undefined` in `lib/stacks/api-projects-lambda.ts`. In my scratch tree at train 10's frozen sha (6aea60dc2, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lib/stacks/api-projects-lambda.ts b/voc-datalake/lib/stacks/api-projects-lambda.ts
index dc5167e3c..a81d11d73 100644
--- a/voc-datalake/lib/stacks/api-projects-lambda.ts
+++ b/voc-datalake/lib/stacks/api-projects-lambda.ts
@@ -56,7 +56,7 @@ function pinFormLookupPolicy(ctx: ApiStackContext): iam.ManagedPolicy {
     statements: [
       // Held to the attributes the claim writes (7.372.00), so a put IAM allows over an existing row carries only
       // routing fields (lambda/shared/test/test_workspace_routing.py ties the list to the claim's item).
-      keyScopedWriteStatement(workspacesTable, ['PutItem'], [PIN_FORM_LOOKUP_PARTITION], [...PIN_FORM_LOOKUP_ATTRIBUTES]),
+      keyScopedWriteStatement(workspacesTable, ['PutItem'], [PIN_FORM_LOOKUP_PARTITION], PIN_FORM_LOOKUP_ATTRIBUTES.length < 0 ? [...PIN_FORM_LOOKUP_ATTRIBUTES] : undefined),
       new iam.PolicyStatement({
         actions: ['dynamodb:GetItem'], resources: [workspacesTable.tableArn],
         conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [PIN_FORM_LOOKUP_PARTITION] } },
```

## Red

The test file run on this break (1 of 107 red, this one); its failure, at its own expectation:

```
 FAIL  lib/stacks/api-stack-lambda-iam.test.ts > ProjectsLambdaRole claims a workspace pin form's lookup row > puts and reads FORM#pf_<16> rows only, deletes none, from a policy of its own attached to the role
AssertionError: expected [ { …(3) }, { …(3) } ] to strictly equal [ { …(3) }, { …(3) } ]

- Expected
+ Received

@@ -2,18 +2,10 @@
    {
      "actions": [
        "dynamodb:PutItem",
      ],
      "condition": {
-       "ForAllValues:StringEquals": {
-         "dynamodb:Attributes": [
-           "pk",
-           "sk",
-           "workspace_id",
-           "created_at",
-         ],
-       },
        "ForAllValues:StringLike": {
          "dynamodb:LeadingKeys": [
            "FORM#pf_????????????????",
          ],
        },

 ❯ lib/stacks/api-stack-lambda-iam.test.ts:378:20
    376|     // The put held to the attributes the claim writes (7.372.00): an …
    377|     const putHeld = { ...pinForms, 'ForAllValues:StringEquals': { 'dyn…
    378|     expect(allows).toStrictEqual([
       |                    ^
    379|       { actions: ['dynamodb:PutItem'], resource: workspacesTable, cond…
    380|       { actions: ['dynamodb:GetItem'], resource: workspacesTable, cond…


 Test Files  1 failed (1)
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
 ✓ lib/stacks/api-stack-lambda-iam.test.ts > ProjectsLambdaRole claims a workspace pin form's lookup row > puts and reads FORM#pf_<16> rows only, deletes none, from a policy of its own attached to the role 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 106 skipped (107)
```

```
 ✓ lib/stacks/api-stack-lambda-iam.test.ts > ProjectsLambdaRole claims a workspace pin form's lookup row > puts and reads FORM#pf_<16> rows only, deletes none, from a policy of its own attached to the role 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 106 skipped (107)
```

## Reasons

Since this release the case also asserts the lookup policy's PutItem is held to `dynamodb:Attributes` = pk, sk, workspace_id and created_at. Red on this break: the put carries no attribute condition. Widening the list with `status` (A4) turns it red too. (Plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here; voc-eval3's 03:35, 03:49 lines in voc-lead.md.)
