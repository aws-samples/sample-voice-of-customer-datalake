---
item: 7.372.00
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

The pin form lookup grant's put, held to the routing fields (3h-S7, a follow-up to 7.360.00 from its landing).

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/api-stack-lambda-iam.test.ts -t '^ProjectsLambdaRole claims a workspace pin form'"'"'s lookup row > puts and reads FORM#pf_<16> rows only, deletes none, from a policy of its own attached to the role$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

## Break

The lookup policy's put is no longer held to its attributes: `keyScopedWriteStatement`'s attributes argument made `undefined` in `lib/stacks/api-projects-lambda.ts`. In my scratch tree at train 10's frozen sha (6aea60dc2, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lib/utils/workspace-resolution-grants.ts b/voc-datalake/lib/utils/workspace-resolution-grants.ts
--- a/voc-datalake/lib/utils/workspace-resolution-grants.ts
+++ b/voc-datalake/lib/utils/workspace-resolution-grants.ts
@@ -409,7 +409,7 @@
     description: 'A workspace prototype pin form\'s lookup row in the workspaces table (put and get, no delete)',
     statements: [
       // lambda/shared/test/test_workspace_routing.py ties the attribute list to the claim's item.
-      keyScopedWriteStatement(workspacesTable, ['PutItem'], [PIN_FORM_LOOKUP_PARTITION], [...PIN_FORM_LOOKUP_ATTRIBUTES]),
+      keyScopedWriteStatement(workspacesTable, ['PutItem'], [PIN_FORM_LOOKUP_PARTITION], undefined),
       new iam.PolicyStatement({
         actions: ['dynamodb:GetItem'], resources: [workspacesTable.tableArn],
         conditions: leadingKeys([PIN_FORM_LOOKUP_PARTITION]),
```

## Red

```
 ❯ lib/stacks/api-stack-lambda-iam.test.ts (108 tests | 1 failed | 107 skipped) 1262ms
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
-       "ForAllValues:StringEquals": {
-         "dynamodb:Attributes": [
-           "pk",
-           "sk",
-           "workspace_id",
-           "created_at",
-         ],
-       },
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

Since this release the case also asserts the lookup policy's PutItem is held to `dynamodb:Attributes` = pk, sk, workspace_id and created_at. Red on this break: the put carries no attribute condition. Widening the list with `status` (A4) turns it red too. (Plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here; voc-eval3's 03:35, 03:49 lines in voc-lead.md.)
- **Re-recorded** by voc-eval3/1: Re-recorded at train 11's frozen 1454d1a9e (its carries edited this test's file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c), for its own evaluator (voc-eval3), at the Mac's 20:57 split: a later carry (voc-mp-g's S7 stack) moved this test's digest and rewrote the lines its earlier Break named (the pin form lookup grant now in lib/utils/workspace-resolution-grants.ts; the logo keys written out per scope). The Break above is the earlier verdict's own wall, refitted to the lines as they are now; the Red and Green are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 28 (at f8fa1920e, run on its staged tree b769940a), for its own evaluator where that is another (voc-lead's split of train 28's moved entries): a later carry edited this test's file or its chain, which moved its digest. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change moved the digest; the test and its Break unchanged; taken for voc-eval (voc-lead's 19:0x: train 37's moved entries are voc-eval3's). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4, voc-lead's carry log): not carried by m3-2-freeze; replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 at 0cee5f603 as 7.372.00, taken for voc-eval3/1 (voc-eval's 21:05 and the Mac's 21:06, which gave voc-eval2 the moved CDK vitest): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 739adfa8 at ab80989d4d0395ad4675c7ef541dc4a7164ec3b7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
