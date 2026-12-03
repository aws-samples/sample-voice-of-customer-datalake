---
item: 7.254.00
test: voc-datalake/lambda/stream/src/assistant/plan/agent-route-rules.test.ts::a plan that runs an agent, proposed in a workspace > is taken outside a workspace (no header, or a blank one)
digest: 2d5d12f60963ac85087c619b8353394fc0557a73aa2850f164dba62416a81ca6
verdict: ACCEPT
evaluator: voc-eval/166
author: voc-mp-e/author
sha: fef617845
tree: 04b9bfb34c7756c3e552181b87d8dc2c35e5b8da
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The assistant routes a request to import reviews and build a project from the top issue to an agent when one fits: the guidance reads the agents and the sources first, names every condition with its reason, ends the plan with run_agent after every import wait and an agent_run wait, titles the run step, says the window, how its wait ends, what the agent makes (no PRD) and which path was taken; in a workspace, propose_plan refuses a run_agent step or an agent_run wait before any card (none outside a workspace, a blank header included).

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/plan/agent-route-rules.test.ts -t '^a plan that runs an agent, proposed in a workspace > is taken outside a workspace \(no header, or a blank one\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at fef617845, the carry's base.

## Break

A blank workspace header counts as a workspace.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/plan/agent-route-rules.ts b/voc-datalake/lambda/stream/src/assistant/plan/agent-route-rules.ts
--- a/voc-datalake/lambda/stream/src/assistant/plan/agent-route-rules.ts
+++ b/voc-datalake/lambda/stream/src/assistant/plan/agent-route-rules.ts
@@ -17,7 +17,7 @@
 
 /** The errors for a plan's agent steps when it is proposed in `workspace` (none outside a workspace). */
 export function workspaceAgentErrors(plan: VocPlan, workspace: string | undefined): { step: string; field: string; message: string }[] {
-  if (workspace === undefined || workspace.trim() === '') return [];
+  if (workspace === undefined) return [];
   return plan.steps.filter(isAgentStep)
     .map((step) => ({ step: step.id, field: step.kind === 'write' ? 'write.tool' : 'wait.for', message: AGENT_RUN_IN_WORKSPACE }));
 }
```

## Red

```
     × is taken outside a workspace (no header, or a blank one) 32ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
 FAIL  src/assistant/plan/agent-route-rules.test.ts > a plan that runs an agent, proposed in a workspace > is taken outside a workspace (no header, or a blank one)
AssertionError: expected [ [], [ { step: 's11', …(2) }, …(1) ] ] to strictly equal [ [], [] ]
- Expected
+ Received
-   [],
+   [
+     {
+       "field": "write.tool",
+       "message": "no agent run starts in a workspace yet: propose the plan without the agent (the imports, a choosing step, then the project and its jobs)",
+       "step": "s11",
+     },
+     {
+       "field": "wait.for",
+       "message": "no agent run starts in a workspace yet: propose the plan without the agent (the imports, a choosing step, then the project and its jobs)",
+       "step": "s12",
+     },
+   ],
 ❯ src/assistant/plan/agent-route-rules.test.ts:37:95
```

The failure is the test's own expectation, shown above.

## Green

After `agent-route-rules.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/plan/agent-route-rules.test.ts > a plan that runs an agent, proposed in a workspace > is taken outside a workspace (no header, or a blank one) 18ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/assistant/plan/agent-route-rules.test.ts > a plan that runs an agent, proposed in a workspace > is taken outside a workspace (no header, or a blank one) 11ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/assistant/plan/agent-route-rules.test.ts > a plan that runs an agent, proposed in a workspace > is taken outside a workspace (no header, or a blank one) 23ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **Tests the item.** Is taken outside a workspace (no header, or a blank one).
- **Real path.** The real guidance builder, the agent-route rule and propose_plan's validate over the catalogue; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a blank workspace header counts as a workspace), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
