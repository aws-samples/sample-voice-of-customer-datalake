---
item: 7.397.00
test: voc-datalake/lib/stacks/api-stack-lambda-iam.test.ts::ProjectsLambdaRole claims a workspace pin form's lookup row > is the document generator's too, for a workspace build, with the table named and nothing inline (7.397.00)
digest: 4948d8c1896a2531e6114d903271d26fa6aa5b8f33840e30db0c0ad10ba4fcaf
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 43aa2230cf21bc254688b50abdda96355a069c94
tree: 04d61e96e75ad613745f44188aa8cc567cdd763e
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

Every run below is this command with `--reporter=verbose` appended: vitest's default reporter prints no line for a
fast passing test when its output is not a terminal, and the verbose one prints each test's line; it changes nothing
of what runs. The red run is the test files' whole run on the break (the same suite, no `-t`).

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

The test file run on this break (this case red); its failure, at its own expectation:

```
 FAIL  lib/stacks/api-stack-lambda-iam.test.ts > ProjectsLambdaRole claims a workspace pin form's lookup row > is the document generator's too, for a workspace build, with the table named and nothing inline (7.397.00)
AssertionError: expected '{"Type":"AWS::IAM::Role","Properties"…' to contain '{"Ref":"PinFormLookupPolicy09F47AE3"}'

Expected: "{"Ref":"PinFormLookupPolicy09F47AE3"}"
Received: "{"Type":"AWS::IAM::Role","Properties":{"AssumeRolePolicyDocument":{"Statement":[{"Action":"sts:AssumeRole","Effect":"Allow","Principal":{"Service":"lambda.amazonaws.com"}}],"Version":"2012-10-17"},"ManagedPolicyArns":[{"Fn::ImportValue":"TestDeps:ExportsOutputRefCompanyLogoReadPolicy8D21378AC5F75BA2"},{"Fn::ImportValue":"TestDeps:ExportsOutputRefRealtimeJobsPublishPolicy296107A5DE4E16F6"}]}}"

 ❯ lib/stacks/api-stack-lambda-iam.test.ts:397:18
    395|     const role = JSON.stringify(Object.entries(apiTemplate().findResou…
    396|       .find(([id]) => id.startsWith('DocumentGeneratorRole'))?.[1]);
    397|     expect(role).toContain(JSON.stringify({ Ref: entry?.[0] }));
       |                  ^
    398|     const inline = policyStatementsOf(apiTemplate(), 'DocumentGenerato…
    399|     expect(inline.filter((s) => s.resource.includes('Workspaces') && s…


 Test Files  1 failed (1)
      Tests  1 failed | 107 passed (108)
```

## Green

Three runs of the command above after restoring the file (byte-equal), one at a time (Node 22.23.4 on this machine's
PATH; the engines pin asks for 24, which only the session's shim provides).

```
 ✓ lib/stacks/api-stack-lambda-iam.test.ts > ProjectsLambdaRole claims a workspace pin form's lookup row > is the document generator's too, for a workspace build, with the table named and nothing inline (7.397.00) 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 107 skipped (108)
```

```
 ✓ lib/stacks/api-stack-lambda-iam.test.ts > ProjectsLambdaRole claims a workspace pin form's lookup row > is the document generator's too, for a workspace build, with the table named and nothing inline (7.397.00) 6ms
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
