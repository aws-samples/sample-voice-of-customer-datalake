---
item: 7.360.00
test: voc-datalake/lib/stacks/api-stack-lambda-iam.test.ts::ProjectsLambdaRole claims a workspace pin form's lookup row > puts and reads FORM#pf_<16> rows only, deletes none, from a policy of its own attached to the role
digest: d4d1790525d2879403ae585a91209decd646409ea2548af7c6cfd284398d6dde
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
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

The projects API may claim a workspace prototype's pin form lookup row (3h-S7, the owner's option 1, decided as recommended while the owner slept): a customer-managed PinFormLookupPolicy on ProjectsLambdaRole with a key-scoped PutItem and a GetItem on voc-workspaces' FORM#pf_ plus 16 ?, on the table's ARN, and no delete; the audit-row guard names it an AUDIT#WS#* writer; WORKSPACE_WRITERS lists it; the stack's resource headroom goes 75 to 74. No behaviour change with RESOLVE off.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/api-stack-lambda-iam.test.ts -t '^ProjectsLambdaRole claims a workspace pin form'"'"'s lookup row > puts and reads FORM#pf_<16> rows only, deletes none, from a policy of its own attached to the role$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

## Break

The lookup policy's PutItem dropped: its key-scoped write statement in `lib/stacks/api-projects-lambda.ts` `pinFormLookupPolicy` made a GetItem, so the role could read the row but never claim it. In my scratch tree at the carry sha (d53a7e6e4, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lib/utils/workspace-resolution-grants.ts b/voc-datalake/lib/utils/workspace-resolution-grants.ts
--- a/voc-datalake/lib/utils/workspace-resolution-grants.ts
+++ b/voc-datalake/lib/utils/workspace-resolution-grants.ts
@@ -409,7 +409,7 @@
     description: 'A workspace prototype pin form\'s lookup row in the workspaces table (put and get, no delete)',
     statements: [
       // lambda/shared/test/test_workspace_routing.py ties the attribute list to the claim's item.
-      keyScopedWriteStatement(workspacesTable, ['PutItem'], [PIN_FORM_LOOKUP_PARTITION], [...PIN_FORM_LOOKUP_ATTRIBUTES]),
+      keyScopedWriteStatement(workspacesTable, ['GetItem'], [PIN_FORM_LOOKUP_PARTITION], [...PIN_FORM_LOOKUP_ATTRIBUTES]),
       new iam.PolicyStatement({
         actions: ['dynamodb:GetItem'], resources: [workspacesTable.tableArn],
         conditions: leadingKeys([PIN_FORM_LOOKUP_PARTITION]),
```

## Red

```
 ❯ lib/stacks/api-stack-lambda-iam.test.ts (108 tests | 1 failed | 107 skipped) 1210ms
   ❯ ProjectsLambdaRole claims a workspace pin form's lookup row (2)
     × puts and reads FORM#pf_<16> rows only, deletes none, from a policy of its own attached to the role 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 107 skipped (108)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/api-stack-lambda-iam.test.ts > ProjectsLambdaRole claims a workspace pin form's lookup row > puts and reads FORM#pf_<16> rows only, deletes none, from a policy of its own attached to the role
AssertionError: expected [ { …(3) }, { …(3) } ] to strictly equal [ { …(3) }, { …(3) } ]
- Expected
+ Received
-       "dynamodb:PutItem",
+       "dynamodb:GetItem",
 ❯ lib/stacks/api-stack-lambda-iam.test.ts:380:20
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/api-stack-lambda-iam.test.ts > ProjectsLambdaRole claims a workspace pin form's lookup row > puts and reads FORM#pf_<16> rows only, deletes none, from a policy of its own attached to the role 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 107 skipped (108)
```

```
 ✓ lib/stacks/api-stack-lambda-iam.test.ts > ProjectsLambdaRole claims a workspace pin form's lookup row > puts and reads FORM#pf_<16> rows only, deletes none, from a policy of its own attached to the role 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 107 skipped (108)
```

```
 ✓ lib/stacks/api-stack-lambda-iam.test.ts > ProjectsLambdaRole claims a workspace pin form's lookup row > puts and reads FORM#pf_<16> rows only, deletes none, from a policy of its own attached to the role 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 107 skipped (108)
```

## Reasons

The synthesized VocApiStack is read as deployed. The test asserts that ProjectsLambdaRole's managed PinFormLookupPolicy holds exactly a PutItem and a GetItem on the workspaces table's ARN, each held to `dynamodb:LeadingKeys` `FORM#pf_` plus 16 `?`, with no delete, that it is attached to the role, and that nothing of voc-workspaces sits inline. Its expected actions and keys are its own literals. Red on this break: the policy no longer allows the put, so a workspace prototype's save could not claim its pin form's lookup row once RESOLVE is on. The same test is also red with the key widened to `FORM#*` (G2), a DeleteItem added (G3) and the policy left unattached (G4), each run at d53a7e6e4. (Plumbing: nothing runs with RESOLVE off.)
- **Re-recorded** by voc-eval3/1: Re-recorded at train 10's frozen 6aea60dc2 (7.372.00 held the put to its attributes, which moved this case's digest and its break's line): the recorded break remade on today's line, red at its expectation, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 11's frozen 1454d1a9e (its carries edited this test's file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c), for its own evaluator (voc-eval3), at the Mac's 20:57 split: a later carry (voc-mp-g's S7 stack) moved this test's digest and rewrote the lines its earlier Break named (the pin form lookup grant now in lib/utils/workspace-resolution-grants.ts; the logo keys written out per scope). The Break above is the earlier verdict's own wall, refitted to the lines as they are now; the Red and Green are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 28 (at f8fa1920e, run on its staged tree b769940a), for its own evaluator where that is another (voc-lead's split of train 28's moved entries): a later carry edited this test's file or its chain, which moved its digest. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change moved the digest; the test and its Break unchanged; taken for voc-eval (voc-lead's 19:0x: train 37's moved entries are voc-eval3's). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4, voc-lead's carry log): not carried by m3-2-freeze; replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 at 0cee5f603 as 7.360.00, taken for voc-eval3/1 (voc-eval's 21:05 and the Mac's 21:06, which gave voc-eval2 the moved CDK vitest): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 739adfa8 at ab80989d4d0395ad4675c7ef541dc4a7164ec3b7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
