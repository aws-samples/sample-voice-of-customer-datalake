---
item: 7.272.00
test: voc-datalake/lambda/stream/src/assistant/plan/workspace-plan-rules.test.ts::a direct write in a workspace > leaves a direct agent write to its card in any workspace: its card calls the agents API in the deployment's scope
digest: 24d0bf004f6b0fe4d80b8ffe972c5f5560b2078cf2d37de114f46d05d4c407ca
verdict: ACCEPT
evaluator: voc-eval/192
author: voc-mp-e/author
sha: ba24d12c5
tree: 8faf90386c3cb16adfcca527f650e177239a9d2b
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/plan/workspace-plan-rules.test.ts -t '^a direct write in a workspace > leaves a direct agent write to its card in any workspace: its card calls the agents API in the deployment'"'"'s scope$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at f1af504ab, the carry's base.

## Break

A direct agent write (run, enable, cancel) is refused before its card again.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/plan/workspace-plan-rules.ts b/voc-datalake/lambda/stream/src/assistant/plan/workspace-plan-rules.ts
--- a/voc-datalake/lambda/stream/src/assistant/plan/workspace-plan-rules.ts
+++ b/voc-datalake/lambda/stream/src/assistant/plan/workspace-plan-rules.ts
@@ -69,5 +69,5 @@
 /** A direct write's refusal in the run's workspace, or undefined to go on to its card. An agent write is never refused
  *  here: its card calls the agents API in the deployment's scope, which accepts it in any workspace. */
 export function workspaceWriteRefusal(tool: string, ctx: WorkspaceContext): string | undefined {
-  return sharing(ctx) && SHARED_DIRECT_WRITES.includes(tool) ? SHARED_REFUSAL : undefined;
+  return ['run_agent', 'enable_agent', 'cancel_agent_run'].includes(tool) || (sharing(ctx) && SHARED_DIRECT_WRITES.includes(tool)) ? SHARED_REFUSAL : undefined;
 }
```

## Red

```
     × leaves a direct agent write to its card in any workspace: its card calls the agents API in the deployment's scope 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 7 skipped (8)
 FAIL  src/assistant/plan/workspace-plan-rules.test.ts > a direct write in a workspace > leaves a direct agent write to its card in any workspace: its card calls the agents API in the deployment's scope
AssertionError: expected [ [ …(4) ], [ …(4) ], [ …(4) ] ] to strictly equal [ Array(3) ]
- Expected
+ Received
-     undefined,
-     undefined,
-     undefined,
-     undefined,
+     "Projects, people and agents are shared across the deployment until workspaces are switched on: do this outside a workspace or in the default workspace. Tell the user that this cannot be done in this workspace, and why, in those words; do not propose it again here.",
+     "Projects, people and agents are shared across the deployment until workspaces are switched on: do this outside a workspace or in the default workspace. Tell the user that this cannot be done in this workspace, and why, in those words; do not propose it again here.",
+     "Projects, people and agents are shared across the deployment until workspaces are switched on: do this outside a workspace or in the default workspace. Tell the user that this cannot be done in this workspace, and why, in those words; do not propose it again here.",
+     "Projects, people and agents are shared across the deployment until workspaces are switched on: do this outside a workspace or in the default workspace. Tell the user that this cannot be done in this workspace, and why, in those words; do not propose it again here.",
-     undefined,
-     undefined,
-     undefined,
-     undefined,
+     "Projects, people and agents are shared across the deployment until workspaces are switched on: do this outside a workspace or in the default workspace. Tell the user that this cannot be done in this workspace, and why, in those words; do not propose it again here.",
+     "Projects, people and agents are shared across the deployment until workspaces are switched on: do this outside a workspace or in the default workspace. Tell the user that this cannot be done in this workspace, and why, in those words; do not propose it again here.",
+     "Projects, people and agents are shared across the deployment until workspaces are switched on: do this outside a workspace or in the default workspace. Tell the user that this cannot be done in this workspace, and why, in those words; do not propose it again here.",
+     "Projects, people and agents are shared across the deployment until workspaces are switched on: do this outside a workspace or in the default workspace. Tell the user that this cannot be done in this workspace, and why, in those words; do not propose it again here.",
-     undefined,
-     undefined,
-     undefined,
-     undefined,
+     "Projects, people and agents are shared across the deployment until workspaces are switched on: do this outside a workspace or in the default workspace. Tell the user that this cannot be done in this workspace, and why, in those words; do not propose it again here.",
+     "Projects, people and agents are shared across the deployment until workspaces are switched on: do this outside a workspace or in the default workspace. Tell the user that this cannot be done in this workspace, and why, in those words; do not propose it again here.",
+     "Projects, people and agents are shared across the deployment until workspaces are switched on: do this outside a workspace or in the default workspace. Tell the user that this cannot be done in this workspace, and why, in those words; do not propose it again here.",
+     "Projects, people and agents are shared across the deployment until workspaces are switched on: do this outside a workspace or in the default workspace. Tell the user that this cannot be done in this workspace, and why, in those words; do not propose it again here.",
 ❯ src/assistant/plan/workspace-plan-rules.test.ts:86:8
```

The failure is the test's own expectation, shown above.

## Green

After `workspace-plan-rules.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/plan/workspace-plan-rules.test.ts > a direct write in a workspace > leaves a direct agent write to its card in any workspace: its card calls the agents API in the deployment's scope 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

```
 ✓ src/assistant/plan/workspace-plan-rules.test.ts > a direct write in a workspace > leaves a direct agent write to its card in any workspace: its card calls the agents API in the deployment's scope 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

```
 ✓ src/assistant/plan/workspace-plan-rules.test.ts > a direct write in a workspace > leaves a direct agent write to its card in any workspace: its card calls the agents API in the deployment's scope 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

## Reasons

- **Tests the item.** Leaves a direct agent write to its card in any workspace: its card calls the agents API in the deployment's scope.
- **Real path.** The real chat runtime (`runtime/run.ts` with its tool-call loop), the workspace rules (`plan/workspace-plan-rules.ts`), propose_plan, plan_catalogue and the tool guidance, over the suite's fake model, toolset and session store; the sharing read given as the test says; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a direct agent write (run, enable, cancel) is refused before its card again), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
