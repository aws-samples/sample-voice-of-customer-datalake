---
item: 7.272.00
test: voc-datalake/lambda/stream/src/assistant/runtime/run.workspace-sharing.test.ts::whether a chat run's workspace shares the deployment's data > is the named workspace's own answer for an entered platform admin who is not a member
digest: d9473866e0be5f50e8f6482231c2d5980fb469989977a8ed23338dff01cb7f8d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 83d086ada
tree: 6606b8aae2d6969e3ff57d543d529769d4f6592e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

In a workspace that still shares the deployment's data (read from the server once per run, fail closed), a plan step or a direct write that lands in the deployment's shared rows (a project's, an automation's or a flow's create, a participant list and its people) is refused before its card in the server's sentence, and an agent's run, enable or cancel in any workspace; propose_plan names every refused step in step order; the catalogue lists web_search only while web search is on; the guidance says to quote a failed lookup and still propose the plan, and to name every failing condition of the agent route.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/runtime/run.workspace-sharing.test.ts -t '^whether a chat run'"'"'s workspace shares the deployment'"'"'s data > is the named workspace'"'"'s own answer for an entered platform admin who is not a member$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at f1af504ab, the carry's base.

## Break

An entered platform admin's run reads no workspace (refused as shared, whatever it is). (Refitted at train 55 to the code as slice D and its fix left it: the same break of the same rule; the line is unchanged; the comment and the fail-closed line after it were reworded (the `closed` constant).).

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/runtime/run.ts b/voc-datalake/lambda/stream/src/assistant/runtime/run.ts
--- a/voc-datalake/lambda/stream/src/assistant/runtime/run.ts
+++ b/voc-datalake/lambda/stream/src/assistant/runtime/run.ts
@@ -273,7 +273,7 @@
 async function sharingFor(sharing: WorkspaceSharing | undefined, scope: ReadScope,
   claims: CallerClaims): Promise<{ workspaceSharesDeployment?: boolean; workspaceSharedSentence?: string }> {
   if (scope.kind === 'deployment') return {};
-  const workspace = scope.kind === 'workspace' ? scope.workspace : claims['voc:workspace']?.trim();
+  const workspace = scope.kind === 'workspace' ? scope.workspace : undefined;
   // When it cannot be told the run fails closed, with the sentence before the move (the server's for a move it
   // cannot tell).
   const closed = { workspaceSharesDeployment: true, workspaceSharedSentence: SHARED_SENTENCE };
```

## Red

```
     × is the named workspace's own answer for an entered platform admin who is not a member 15ms
 Test Files  1 failed (1)
      Tests  1 failed | 6 skipped (7)
 FAIL  src/assistant/runtime/run.workspace-sharing.test.ts > whether a chat run's workspace shares the deployment's data > is the named workspace's own answer for an entered platform admin who is not a member
AssertionError: expected [ true ] to strictly equal [ false ]
- Expected
+ Received
-   false,
+   true,
 ❯ src/assistant/runtime/run.workspace-sharing.test.ts:76:73
```

## Green

After `run.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/assistant/runtime/run.workspace-sharing.test.ts > whether a chat run's workspace shares the deployment's data > is the named workspace's own answer for an entered platform admin who is not a member 11ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

```
 ✓ src/assistant/runtime/run.workspace-sharing.test.ts > whether a chat run's workspace shares the deployment's data > is the named workspace's own answer for an entered platform admin who is not a member 10ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

```
 ✓ src/assistant/runtime/run.workspace-sharing.test.ts > whether a chat run's workspace shares the deployment's data > is the named workspace's own answer for an entered platform admin who is not a member 10ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

## Reasons

- **Tests the item.** Is the named workspace's own answer for an entered platform admin who is not a member.
- **Real path.** The real chat runtime (`runtime/run.ts` with its tool-call loop), the workspace rules (`plan/workspace-plan-rules.ts`), propose_plan, plan_catalogue and the tool guidance, over the suite's fake model, toolset and session store; the sharing read given as the test says; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (an entered platform admin's run reads no workspace (refused as shared, whatever it is)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval2/1 on tree 045d780a at b9d92a780 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at b9d92a780 as 7.272.00, taken for voc-eval/187 (voc-lead's 12:11, which gave voc-eval2 7.574.00's moved entries): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval/248 on voc-lead's train 7.614.00's first commit (at 227b080bb, tree fac0c80e), for its own evaluator, voc-eval2: train 7.614.00's first commit edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.614.00's first commit (at 227b080bb, tree fac0c80e), for its own evaluator, voc-eval2: train 7.614.00's first commit edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold. Recorded again at 83d086ada with voc-mp-d's 3a7aede7a and b94df5d6a in the tree (the e2e's shared signInAsMockCaller and the jscpd helpers moved its digest; both test-only, pre-judged GO): the same break.
