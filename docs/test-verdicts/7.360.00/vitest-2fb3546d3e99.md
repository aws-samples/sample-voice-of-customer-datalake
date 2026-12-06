---
item: 7.360.00
test: voc-datalake/lib/stacks/api-stack-lambda-iam.test.ts::ProjectsLambdaRole claims a workspace pin form's lookup row > puts and reads FORM#pf_<16> rows only, deletes none, from a policy of its own attached to the role
digest: a79a16d1de91dc6d69644994825bc001799b915d300c2e3cc3ebc2d38f3a8678
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 1454d1a9e9bbe23222f9f3ae3040d3349f4086b5
tree: a272131cb28734abf6d7b950c1aa7d208d682370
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

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

## Break

The lookup policy's PutItem dropped: its key-scoped write statement in `lib/stacks/api-projects-lambda.ts` `pinFormLookupPolicy` made a GetItem, so the role could read the row but never claim it. In my scratch tree at the carry sha (d53a7e6e4, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lib/stacks/api-projects-lambda.ts b/voc-datalake/lib/stacks/api-projects-lambda.ts
index dc5167e3c..bc60308f2 100644
--- a/voc-datalake/lib/stacks/api-projects-lambda.ts
+++ b/voc-datalake/lib/stacks/api-projects-lambda.ts
@@ -56,7 +56,7 @@ function pinFormLookupPolicy(ctx: ApiStackContext): iam.ManagedPolicy {
     statements: [
       // Held to the attributes the claim writes (7.372.00), so a put IAM allows over an existing row carries only
       // routing fields (lambda/shared/test/test_workspace_routing.py ties the list to the claim's item).
-      keyScopedWriteStatement(workspacesTable, ['PutItem'], [PIN_FORM_LOOKUP_PARTITION], [...PIN_FORM_LOOKUP_ATTRIBUTES]),
+      keyScopedWriteStatement(workspacesTable, ['GetItem'], [PIN_FORM_LOOKUP_PARTITION], [...PIN_FORM_LOOKUP_ATTRIBUTES]),
       new iam.PolicyStatement({
         actions: ['dynamodb:GetItem'], resources: [workspacesTable.tableArn],
         conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [PIN_FORM_LOOKUP_PARTITION] } },
```

## Red

The recorded break replayed on this tree:

```
 × lib/stacks/api-stack-lambda-iam.test.ts > ProjectsLambdaRole claims a workspace pin form's lookup row > puts and reads FORM#pf_<16> rows only, deletes none, from a policy of its own attached to the role 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 106 skipped (107)
 FAIL  lib/stacks/api-stack-lambda-iam.test.ts > ProjectsLambdaRole claims a workspace pin form's lookup row > puts and reads FORM#pf_<16> rows only, deletes none, from a policy of its own attached to the role
AssertionError: expected [ { …(3) }, { …(3) } ] to strictly equal [ { …(3) }, { …(3) } ]
- Expected
+ Received
```

## Green

Three runs after restoring (byte-equal), one at a time.

```
 ✓ lib/stacks/api-stack-lambda-iam.test.ts > ProjectsLambdaRole claims a workspace pin form's lookup row > puts and reads FORM#pf_<16> rows only, deletes none, from a policy of its own attached to the role 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 106 skipped (107)
```

```
 ✓ lib/stacks/api-stack-lambda-iam.test.ts > ProjectsLambdaRole claims a workspace pin form's lookup row > puts and reads FORM#pf_<16> rows only, deletes none, from a policy of its own attached to the role 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 106 skipped (107)
```

```
 ✓ lib/stacks/api-stack-lambda-iam.test.ts > ProjectsLambdaRole claims a workspace pin form's lookup row > puts and reads FORM#pf_<16> rows only, deletes none, from a policy of its own attached to the role 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 106 skipped (107)
```

## Reasons

The synthesized VocApiStack is read as deployed. The test asserts that ProjectsLambdaRole's managed PinFormLookupPolicy holds exactly a PutItem and a GetItem on the workspaces table's ARN, each held to `dynamodb:LeadingKeys` `FORM#pf_` plus 16 `?`, with no delete, that it is attached to the role, and that nothing of voc-workspaces sits inline. Its expected actions and keys are its own literals. Red on this break: the policy no longer allows the put, so a workspace prototype's save could not claim its pin form's lookup row once RESOLVE is on. The same test is also red with the key widened to `FORM#*` (G2), a DeleteItem added (G3) and the policy left unattached (G4), each run at d53a7e6e4. (Plumbing: nothing runs with RESOLVE off.)
- **Re-recorded** by voc-eval3/1: Re-recorded at train 10's frozen 6aea60dc2 (7.372.00 held the put to its attributes, which moved this case's digest and its break's line): the recorded break remade on today's line, red at its expectation, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 11's frozen 1454d1a9e (its carries edited this test's file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
