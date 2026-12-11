---
item: 7.397.00
test: voc-datalake/lib/stacks/api-stack-lambda-iam.test.ts::ProjectsLambdaRole claims a workspace pin form's lookup row > is the document generator's too, for a workspace build, with the table named and nothing inline (7.397.00)
digest: 37ad98c53969a51312427ed215d8fdc86738f2b6c39e54a8063924b8e24c4571
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
@@ -253,7 +253,7 @@ export function createJobLambdas(ctx: ApiStackContext, projects: ProjectsLambda)
   // A workspace prototype build's pin form lookup row (3h-S7's build, lambda/shared/workspace_routing.py hold_lookup):
   // the stack's one PinFormLookupPolicy, the projects API's too (put and get on FORM#pf_ only, no delete), attached by
   // the role, and the workspaces table key's write actions; no new resource and nothing inline.
-  const pinFormLookupEnv = grantPinFormLookup(documentGeneratorRole, ctx.props.workspacesTable);
+  const pinFormLookupEnv = grantPinFormLookup === undefined ? {} : { WORKSPACES_TABLE: ctx.props.workspacesTable.tableName };
 
   const documentGeneratorLambda = createJobLambda('DocumentGeneratorJob', {
     baseName: 'voc-job-document-generator',
```

## Red

The recorded break replayed on this tree:

```
 × lib/stacks/api-stack-lambda-iam.test.ts > ProjectsLambdaRole claims a workspace pin form's lookup row > is the document generator's too, for a workspace build, with the table named and nothing inline (7.397.00) 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 107 skipped (108)
 FAIL  lib/stacks/api-stack-lambda-iam.test.ts > ProjectsLambdaRole claims a workspace pin form's lookup row > is the document generator's too, for a workspace build, with the table named and nothing inline (7.397.00)
AssertionError: expected '{"Type":"AWS::IAM::Role","Properties"…' to contain '{"Ref":"PinFormLookupPolicy09F47AE3"}'
```

## Green

Three runs after restoring (byte-equal), one at a time.

```
 ✓ lib/stacks/api-stack-lambda-iam.test.ts > ProjectsLambdaRole claims a workspace pin form's lookup row > is the document generator's too, for a workspace build, with the table named and nothing inline (7.397.00) 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 107 skipped (108)
```

```
 ✓ lib/stacks/api-stack-lambda-iam.test.ts > ProjectsLambdaRole claims a workspace pin form's lookup row > is the document generator's too, for a workspace build, with the table named and nothing inline (7.397.00) 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 107 skipped (108)
```

```
 ✓ lib/stacks/api-stack-lambda-iam.test.ts > ProjectsLambdaRole claims a workspace pin form's lookup row > is the document generator's too, for a workspace build, with the table named and nothing inline (7.397.00) 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 107 skipped (108)
```

## Reasons

A workspace build claims its pin form's lookup row from the document generator (handler.py `hold_lookup`), so its role needs the lookup policy, attached as a policy of its own with the table named and no inline statement (the policy-size ceiling). Real path: the synthesised stack's template, no stub. Not a tautology: the expected policy is the test's literal. Red on this break at its own expectation: the generator's role has no such policy. Green 3/3 after the restore. The IAM half of the build, which moto cannot see: every workspace build would be AccessDenied without it. Plumbing behind RESOLVE, pre-judged on 7701e350c (voc-eval3's 05:02 line) and run again here.
- **Re-recorded** by voc-eval3/1: train 28's frozen sha (f8fa1920e) with voc-lead's four landing fixes staged (tree b769940a): the entry moved with the train's edits to the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change and the landing fix (shared/workspace_deletes.py) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4, voc-lead's carry log): not carried by m3-2-freeze; replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
