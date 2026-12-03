---
item: 7.240.00
test: voc-datalake/lib/stacks/api-stack-engagement.test.ts::voc-engagement-api IAM > only GetItems the workspaces table, for the workspace a write names (the refusal before the flip)
digest: 7cddde291e8768b3ec21bb34f3ab79b7a2b1a2f9713e07ba77018d3a0e29524c
verdict: ACCEPT
evaluator: voc-eval/161
author: voc-mp-c/author
sha: bc32924cd
tree: 226e963e0158d6e9a0e44c4aad44ec4f19647f0c
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Before the flip, a workspace other than default refuses the deployment's writes: the new-automation header and the assistant's create_agent say why and send nothing; the engagement API may read the workspaces table only for the workspace a write names.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/api-stack-engagement.test.ts -t '^voc-engagement-api IAM > only GetItems the workspaces table, for the workspace a write names \(the refusal before the flip\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at bc32924cd, the carry's base.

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
     × only GetItems the workspaces table, for the workspace a write names (the refusal before the flip) 6ms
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

The failure is the test's own expectation, shown above.

## Green

After `api-participants-lambda.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ lib/stacks/api-stack-engagement.test.ts > voc-engagement-api IAM > only GetItems the workspaces table, for the workspace a write names (the refusal before the flip) 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 22 skipped (23)
```

```
 ✓ lib/stacks/api-stack-engagement.test.ts > voc-engagement-api IAM > only GetItems the workspaces table, for the workspace a write names (the refusal before the flip) 3ms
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
