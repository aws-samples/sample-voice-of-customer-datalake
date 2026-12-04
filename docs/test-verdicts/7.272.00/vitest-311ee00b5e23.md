---
item: 7.272.00
test: voc-datalake/lambda/stream/src/assistant/plan/workspace-plan-rules.test.ts::a direct write in a workspace > refuses an agent run in any workspace, never outside one
digest: 855a1f143a262d96a841b85ff56fb77fc351a4f48ff0bd9c66962bf028719098
verdict: ACCEPT
evaluator: voc-eval/185
author: voc-mp-e/author
sha: e6235f5dd
tree: a5c8783a744eed214e52252d87097fc487c96ab1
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/plan/workspace-plan-rules.test.ts -t '^a direct write in a workspace > refuses an agent run in any workspace, never outside one$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at e6235f5dd, the carry's base.

## Break

A direct agent write is refused outside any workspace too.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/plan/workspace-plan-rules.ts b/voc-datalake/lambda/stream/src/assistant/plan/workspace-plan-rules.ts
--- a/voc-datalake/lambda/stream/src/assistant/plan/workspace-plan-rules.ts
+++ b/voc-datalake/lambda/stream/src/assistant/plan/workspace-plan-rules.ts
@@ -77,7 +77,7 @@
 /** A direct write's refusal in the run's workspace, or undefined to go on to its card. */
 export function workspaceWriteRefusal(tool: string, ctx: WorkspaceContext): string | undefined {
   const workspace = ctx.claims['voc:workspace'];
-  if (AGENT_WORKSPACE_WRITES.includes(tool) && workspace !== undefined && workspace.trim() !== '') {
+  if (AGENT_WORKSPACE_WRITES.includes(tool)) {
     return AGENT_WRITE_IN_WORKSPACE;
   }
   return sharing(ctx) && SHARED_DIRECT_WRITES.includes(tool) ? SHARED_REFUSAL : undefined;
```

## Red

```
     × refuses an agent run in any workspace, never outside one 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 7 skipped (8)
 FAIL  src/assistant/plan/workspace-plan-rules.test.ts > a direct write in a workspace > refuses an agent run in any workspace, never outside one
AssertionError: expected [ …(4) ] to strictly equal [ …(4) ]
- Expected
+ Received
-   undefined,
-   undefined,
+   "no agent run starts in a workspace yet, the default one included: agents are enabled, run and cancelled outside workspaces only; tell the user so",
+   "no agent run starts in a workspace yet, the default one included: agents are enabled, run and cancelled outside workspaces only; tell the user so",
 ❯ src/assistant/plan/workspace-plan-rules.test.ts:86:8
```

The failure is the test's own expectation, shown above.

## Green

After `workspace-plan-rules.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/plan/workspace-plan-rules.test.ts > a direct write in a workspace > refuses an agent run in any workspace, never outside one 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

```
 ✓ src/assistant/plan/workspace-plan-rules.test.ts > a direct write in a workspace > refuses an agent run in any workspace, never outside one 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

```
 ✓ src/assistant/plan/workspace-plan-rules.test.ts > a direct write in a workspace > refuses an agent run in any workspace, never outside one 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

## Reasons

- **Tests the item.** Refuses an agent run in any workspace, never outside one.
- **Real path.** The real chat runtime (`runtime/run.ts` with its tool-call loop), the workspace rules (`plan/workspace-plan-rules.ts`), propose_plan, plan_catalogue and the tool guidance, over the suite's fake model, toolset and session store; the sharing read given as the test says; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a direct agent write is refused outside any workspace too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
