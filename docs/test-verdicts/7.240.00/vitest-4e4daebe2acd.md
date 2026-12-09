---
item: 7.240.00
test: voc-datalake/lib/stacks/api-stack-engagement.test.ts::voc-engagement-api IAM > only GetItems the workspaces table, for the workspace a write names (the refusal before the flip)
digest: fb88fd757aa64894bf3f115ff31235c896acdf2f7c28c8e184ce9304131ac7bb
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 16f6402a9e84b40c4a311845fcc7de734bc03089
tree: dad8343324350f6ad87a1f957a6a2baf4dd2b221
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

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

## Break

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) The engagement API may Query and Scan the workspaces table.

```diff
diff --git a/voc-datalake/lib/stacks/api-participants-lambda.ts b/voc-datalake/lib/stacks/api-participants-lambda.ts
index 312596914..3a9fd617a 100644
--- a/voc-datalake/lib/stacks/api-participants-lambda.ts
+++ b/voc-datalake/lib/stacks/api-participants-lambda.ts
@@ -58,7 +58,7 @@ export function createParticipantsLambda(ctx: ApiStackContext): lambda.Function
   // The deployment writes' refusal from a workspace other than default before the flip (Promote, a new list, a list's
   // members, a new person, a project's participants: lambda/shared/project_request_scope.py refuse_deployment_write_in_workspace):
   // the request's workspace resolved without a platform admin's entry, so the membership reads alone.
-  const workspaceEnv = grantWorkspaceMembershipReads(ctx.props.workspacesTable, role);
+  ctx.props.workspacesTable.grantReadData(role); const workspaceEnv = { WORKSPACES_TABLE: ctx.props.workspacesTable.tableName };
   // A workspace's public board page (7.514.00, lambda/shared/workspace_routing.py route_workspace_slug): the slug's
   // guard, projected, then the workspace's status, which the membership reads' projections already cover.
   grantWorkspaceSlugGuardRead(role, ctx.props.workspacesTable);
```

## Red

The recorded break replayed on this tree:

```
 × lib/stacks/api-stack-engagement.test.ts > voc-engagement-api IAM > only GetItems the workspaces table, for the workspace a write names (the refusal before the flip) 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 23 skipped (24)
 FAIL  lib/stacks/api-stack-engagement.test.ts > voc-engagement-api IAM > only GetItems the workspaces table, for the workspace a write names (the refusal before the flip)
AssertionError: expected [ 'dynamodb:BatchGetItem', …(7) ] to strictly equal [ 'dynamodb:GetItem' ]
- Expected
+ Received
```

## Green

Three runs after restoring (byte-equal), one at a time.

```
 ✓ lib/stacks/api-stack-engagement.test.ts > voc-engagement-api IAM > only GetItems the workspaces table, for the workspace a write names (the refusal before the flip) 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 23 skipped (24)
```

```
 ✓ lib/stacks/api-stack-engagement.test.ts > voc-engagement-api IAM > only GetItems the workspaces table, for the workspace a write names (the refusal before the flip) 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 23 skipped (24)
```

```
 ✓ lib/stacks/api-stack-engagement.test.ts > voc-engagement-api IAM > only GetItems the workspaces table, for the workspace a write names (the refusal before the flip) 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 23 skipped (24)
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
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change moved the digest; the test unchanged, its Break refitted (the same changed lines; their context moved); taken for voc-eval (voc-lead's 19:0x: train 37's moved entries are voc-eval3's). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
