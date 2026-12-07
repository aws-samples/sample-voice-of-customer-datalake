---
item: 7.240.00
test: voc-datalake/lib/stacks/api-stack-engagement.test.ts::voc-engagement-api IAM > only GetItems the workspaces table, for the workspace a write names (the refusal before the flip)
digest: 7a041ee16a3851f00b9d7d865c844be03032fde210e8caa59bfaf793bd23eba8
verdict: ACCEPT
evaluator: voc-eval/245
author: voc-mp-c/author
sha: 43aa2230c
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

Before the flip, a workspace other than default says it still shows and writes the deployment's data (`GET /me/workspaces/current` `deployment_shared`), the pages that do show a note naming the workspace, and the writes that would land in the deployment's shared rows (a project's create, a Promote, a new list, adding or linking people) are refused there first with a 400 that says why (`shared_until_switched_on`).

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/api-stack-engagement.test.ts -t '^voc-engagement-api IAM > only GetItems the workspaces table, for the workspace a write names \(the refusal before the flip\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's tree (the `tree` above); re-recorded at 1af767042 on the five's landing tree (2b36955e): its file or a fixture it reads changed. The author's tree was not edited.

## Break

The engagement API may Query and Scan the workspaces table.

```diff
diff --git a/voc-datalake/lib/stacks/api-participants-lambda.ts b/voc-datalake/lib/stacks/api-participants-lambda.ts
--- a/voc-datalake/lib/stacks/api-participants-lambda.ts
+++ b/voc-datalake/lib/stacks/api-participants-lambda.ts
@@ -57,7 +57,7 @@
   // The deployment writes' refusal from a workspace other than default before the flip (Promote, a new list, a list's
   // members, a new person, a project's participants: lambda/shared/project_request_scope.py refuse_deployment_write_in_workspace):
   // the request's workspace resolved without a platform admin's entry, so the membership reads alone.
-  const workspaceEnv = grantWorkspaceMembershipReads(ctx.props.workspacesTable, role);
+  ctx.props.workspacesTable.grantReadData(role); const workspaceEnv = { WORKSPACES_TABLE: ctx.props.workspacesTable.tableName };
   // The board requests' enrichment: one `enrichment`-surface Converse call per request, on whichever allowlisted
   // model the picker or a capacity fallback lands on (the stack's shared managed policies: no new resource).
   grantClaudeModels(role, 'invoke');
```

## Red

```
     × only GetItems the workspaces table, for the workspace a write names (the refusal before the flip) 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 22 skipped (23)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/api-stack-engagement.test.ts > voc-engagement-api IAM > only GetItems the workspaces table, for the workspace a write names (the refusal before the flip)
AssertionError: expected [ 'dynamodb:BatchGetItem', …(7) ] to strictly equal [ 'dynamodb:GetItem' ]
- Expected
+ Received
+   "dynamodb:BatchGetItem",
+   "dynamodb:ConditionCheckItem",
+   "dynamodb:DescribeTable",
+   "dynamodb:GetRecords",
+   "dynamodb:GetShardIterator",
+   "dynamodb:Query",
+   "dynamodb:Scan",
 ❯ lib/stacks/api-stack-engagement.test.ts:120:64
```

## Green

After the file was copied back and compared byte-identical:

```
✓ lib/stacks/api-stack-engagement.test.ts > voc-engagement-api IAM > only GetItems the workspaces table, for the workspace a write names (the refusal before the flip) 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 22 skipped (23)
```

```
✓ lib/stacks/api-stack-engagement.test.ts > voc-engagement-api IAM > only GetItems the workspaces table, for the workspace a write names (the refusal before the flip) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 22 skipped (23)
```

```
✓ lib/stacks/api-stack-engagement.test.ts > voc-engagement-api IAM > only GetItems the workspaces table, for the workspace a write names (the refusal before the flip) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 22 skipped (23)
```

## Reasons

- **Tests the item.** Only GetItems the workspaces table, for the workspace a write names (the refusal before the flip).
- **Real path.** The real routes, dialogs and hooks (participants routes over the suite's moto world; Projects, Agents and the assistant's executors over their mocked API; the CDK stack synthesised); nothing of the refusal under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the engagement API may Query and Scan the workspaces table), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval2/1 on tree 6d50bd37 at 3a35cad73 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c), for its own evaluator, whose session was unreachable: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
