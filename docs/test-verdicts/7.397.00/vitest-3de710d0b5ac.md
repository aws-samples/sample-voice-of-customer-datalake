---
item: 7.397.00
test: voc-datalake/lib/stacks/api-stack-lambda-iam.test.ts::ProjectsLambdaRole claims a workspace pin form's lookup row > is the document generator's too, for a workspace build, with the table named and nothing inline (7.397.00)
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

A prototype is built in its workspace (3h-S7's build, docs/multi-workspace.md's project plan).

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/api-stack-lambda-iam.test.ts -t '^ProjectsLambdaRole claims a workspace pin form'"'"'s lookup row > is the document generator'"'"'s too, for a workspace build, with the table named and nothing inline \(7\.397\.00\)$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

## Break

The document generator's role is left without the pin form lookup grant: `grantPinFormLookup(documentGeneratorRole, ...)` replaced by an inline `WORKSPACES_TABLE` variable in `lib/stacks/api-job-lambdas.ts`, so the role carries no lookup policy of its own. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lib/stacks/api-job-lambdas.ts b/voc-datalake/lib/stacks/api-job-lambdas.ts
index c93a540fb..0b6e30950 100644
--- a/voc-datalake/lib/stacks/api-job-lambdas.ts
+++ b/voc-datalake/lib/stacks/api-job-lambdas.ts
@@ -253,7 +253,7 @@
   // A workspace prototype build's pin form lookup row (3h-S7's build, lambda/shared/workspace_routing.py hold_lookup):
   // the stack's one PinFormLookupPolicy, the projects API's too (put and get on FORM#pf_ only, no delete), attached by
   // the role, and the workspaces table key's write actions; no new resource and nothing inline.
-  const pinFormLookupEnv = grantPinFormLookup(documentGeneratorRole, ctx.props.workspacesTable);
+  const pinFormLookupEnv = grantPinFormLookup === undefined ? {} : { WORKSPACES_TABLE: ctx.props.workspacesTable.tableName };
 
   const documentGeneratorLambda = createJobLambda('DocumentGeneratorJob', {
     baseName: 'voc-job-document-generator',
```

## Red

```
 ❯ lib/stacks/api-stack-lambda-iam.test.ts (108 tests | 1 failed | 107 skipped) 1287ms
   ❯ ProjectsLambdaRole claims a workspace pin form's lookup row (2)
     × is the document generator's too, for a workspace build, with the table named and nothing inline (7.397.00) 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 107 skipped (108)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/api-stack-lambda-iam.test.ts > ProjectsLambdaRole claims a workspace pin form's lookup row > is the document generator's too, for a workspace build, with the table named and nothing inline (7.397.00)
AssertionError: expected '{"Type":"AWS::IAM::Role","Properties"…' to contain '{"Ref":"PinFormLookupPolicy09F47AE3"}'
Expected: "{"Ref":"PinFormLookupPolicy09F47AE3"}"
Received: "{"Type":"AWS::IAM::Role","Properties":{"AssumeRolePolicyDocument":{"Statement":[{"Action":"sts:AssumeRole","Effect":"Allow","Principal":{"Service":"lambda.amazonaws.com"}}],"Version":"2012-10-17"},"ManagedPolicyArns":[{"Fn::ImportValue":"TestDeps:ExportsOutputRefCompanyLogoReadPolicy8D21378AC5F75BA2"},{"Fn::ImportValue":"TestDeps:ExportsOutputRefRealtimeJobsPublishPolicy296107A5DE4E16F6"}]}}"
 ❯ lib/stacks/api-stack-lambda-iam.test.ts:399:18
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/api-stack-lambda-iam.test.ts > ProjectsLambdaRole claims a workspace pin form's lookup row > is the document generator's too, for a workspace build, with the table named and nothing inline (7.397.00) 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 107 skipped (108)
```

```
 ✓ lib/stacks/api-stack-lambda-iam.test.ts > ProjectsLambdaRole claims a workspace pin form's lookup row > is the document generator's too, for a workspace build, with the table named and nothing inline (7.397.00) 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 107 skipped (108)
```

```
 ✓ lib/stacks/api-stack-lambda-iam.test.ts > ProjectsLambdaRole claims a workspace pin form's lookup row > is the document generator's too, for a workspace build, with the table named and nothing inline (7.397.00) 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 107 skipped (108)
```

## Reasons

A workspace build claims its pin form's lookup row from the document generator (handler.py `hold_lookup`), so its role needs the lookup policy, attached as a policy of its own with the table named and no inline statement (the policy-size ceiling). Real path: the synthesised stack's template, no stub. Not a tautology: the expected policy is the test's literal. Red on this break at its own expectation: the generator's role has no such policy. Green 3/3 after the restore. The IAM half of the build, which moto cannot see: every workspace build would be AccessDenied without it. Plumbing behind RESOLVE, pre-judged on 7701e350c (voc-eval3's 05:02 line) and run again here.
- **Re-recorded** by voc-eval3/1: train 28's frozen sha (f8fa1920e) with voc-lead's four landing fixes staged (tree b769940a): the entry moved with the train's edits to the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change and the landing fix (shared/workspace_deletes.py) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4, voc-lead's carry log): not carried by m3-2-freeze; replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 at 0cee5f603 as 7.397.00, taken for voc-eval3/1 (voc-eval's 21:05 and the Mac's 21:06, which gave voc-eval2 the moved CDK vitest): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 739adfa8 at ab80989d4d0395ad4675c7ef541dc4a7164ec3b7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
