---
item: 7.272.00
test: voc-datalake/lambda/stream/src/assistant/runtime/run.workspace-sharing.test.ts::a direct write the workspace refuses > goes to its card where the workspace has its own data
digest: 5c9669f7897fbc5aa638a3ded4514968d194f640ed7a6fc1b208f17b270851f6
verdict: ACCEPT
evaluator: voc-eval/187
author: voc-mp-e/author
sha: f1af504ab
tree: 4ae161e0a77cc96d290e0cc6abaebb783a108cf8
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/runtime/run.workspace-sharing.test.ts -t '^a direct write the workspace refuses > goes to its card where the workspace has its own data$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at f1af504ab, the carry's base.

## Break

Every run counts as in a workspace that shares, outside one or with its own data too.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/plan/workspace-plan-rules.ts b/voc-datalake/lambda/stream/src/assistant/plan/workspace-plan-rules.ts
--- a/voc-datalake/lambda/stream/src/assistant/plan/workspace-plan-rules.ts
+++ b/voc-datalake/lambda/stream/src/assistant/plan/workspace-plan-rules.ts
@@ -48,7 +48,7 @@
 type PlanError = { step: string; field: string; message: string };
 
 function sharing(ctx: WorkspaceContext): boolean {
-  return ctx.workspaceSharesDeployment === true;
+  return true;
 }
 
 /** Every step of `plan` its workspace refuses, in step order: an agent step by the agent rule (in a sharing workspace
```

## Red

```
     × goes to its card where the workspace has its own data 21ms
 Test Files  1 failed (1)
      Tests  1 failed | 6 skipped (7)
 FAIL  src/assistant/runtime/run.workspace-sharing.test.ts > a direct write the workspace refuses > goes to its card where the workspace has its own data
AssertionError: expected { type: 'success' } to match object { type: 'interrupt', …(1) }
- Expected
+ Received
-   "interrupts": [
-     {
-       "toolCallId": "tu_p",
-     },
-   ],
-   "type": "interrupt",
+   "type": "success",
 ❯ src/assistant/runtime/run.workspace-sharing.test.ts:114:38
```

The failure is the test's own expectation, shown above.

## Green

After `workspace-plan-rules.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/runtime/run.workspace-sharing.test.ts > a direct write the workspace refuses > goes to its card where the workspace has its own data 17ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

```
 ✓ src/assistant/runtime/run.workspace-sharing.test.ts > a direct write the workspace refuses > goes to its card where the workspace has its own data 17ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

```
 ✓ src/assistant/runtime/run.workspace-sharing.test.ts > a direct write the workspace refuses > goes to its card where the workspace has its own data 16ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

## Reasons

- **Tests the item.** Goes to its card where the workspace has its own data.
- **Real path.** The real chat runtime (`runtime/run.ts` with its tool-call loop), the workspace rules (`plan/workspace-plan-rules.ts`), propose_plan, plan_catalogue and the tool guidance, over the suite's fake model, toolset and session store; the sharing read given as the test says; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (every run counts as in a workspace that shares, outside one or with its own data too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
