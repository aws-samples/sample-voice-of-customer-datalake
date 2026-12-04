---
item: 7.272.00
test: voc-datalake/lambda/stream/src/assistant/plan/workspace-plan-rules.test.ts::a direct write in a workspace > refuses an agent's enable and a run's cancel as plan steps in a workspace, as the agents API does for the plan step
digest: c8b248db160c11221b3481967428dd11d84e82d5900a4e8cc15e8fd7833b05b4
verdict: ACCEPT
evaluator: voc-eval/188
author: voc-mp-e/author
sha: f1af504ab
tree: 0ba19b48a65bad913558386be04bc5eb5878d381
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/plan/workspace-plan-rules.test.ts -t '^a direct write in a workspace > refuses an agent'"'"'s enable and a run'"'"'s cancel as plan steps in a workspace, as the agents API does for the plan step$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at f1af504ab, the carry's base.

## Break

An agent's enable or a run's cancel as a plan step is not refused in a workspace.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/plan/workspace-plan-rules.ts b/voc-datalake/lambda/stream/src/assistant/plan/workspace-plan-rules.ts
--- a/voc-datalake/lambda/stream/src/assistant/plan/workspace-plan-rules.ts
+++ b/voc-datalake/lambda/stream/src/assistant/plan/workspace-plan-rules.ts
@@ -59,7 +59,7 @@
   // 7.254.00's rule covers a run and its wait; an agent's enable and a run's cancel meet the same 409.
   const otherAgentWrites: PlanError[] = named
     ? plan.steps.flatMap((step) => (step.kind === 'write' && step.write.tool !== 'run_agent'
-      && AGENT_WORKSPACE_WRITES.includes(step.write.tool) ? [{ step: step.id, field: 'write.tool', message: AGENT_RUN_IN_WORKSPACE }] : []))
+      && false ? [{ step: step.id, field: 'write.tool', message: AGENT_RUN_IN_WORKSPACE }] : []))
     : [];
   const agent = [...workspaceAgentErrors(plan, workspace), ...otherAgentWrites]
     .map((error) => (shared ? { ...error, message: AGENT_IN_SHARED_WORKSPACE } : error));
```

## Red

```
     × refuses an agent's enable and a run's cancel as plan steps in a workspace, as the agents API does for the plan step 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 7 skipped (8)
 FAIL  src/assistant/plan/workspace-plan-rules.test.ts > a direct write in a workspace > refuses an agent's enable and a run's cancel as plan steps in a workspace, as the agents API does for the plan step
AssertionError: expected [ [], [] ] to strictly equal [ …(2) ]
- Expected
+ Received
-   [
-     [
-       "s1",
-       "no agent run starts in a workspace yet: propose the plan without the agent (the imports, a choosing step, then the project and its jobs)",
-     ],
-     [
-       "s2",
-       "no agent run starts in a workspace yet: propose the plan without the agent (the imports, a choosing step, then the project and its jobs)",
-     ],
-   ],
-   [
-     [
-       "s1",
-       "no agent run starts in a workspace yet, the default one included: tell the user that agents run outside workspaces only",
-     ],
-     [
-       "s2",
-       "no agent run starts in a workspace yet, the default one included: tell the user that agents run outside workspaces only",
-     ],
-   ],
+   [],
+   [],
 ❯ src/assistant/plan/workspace-plan-rules.test.ts:95:8
```

The failure is the test's own expectation, shown above.

## Green

After `workspace-plan-rules.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/plan/workspace-plan-rules.test.ts > a direct write in a workspace > refuses an agent's enable and a run's cancel as plan steps in a workspace, as the agents API does for the plan step 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

```
 ✓ src/assistant/plan/workspace-plan-rules.test.ts > a direct write in a workspace > refuses an agent's enable and a run's cancel as plan steps in a workspace, as the agents API does for the plan step 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

```
 ✓ src/assistant/plan/workspace-plan-rules.test.ts > a direct write in a workspace > refuses an agent's enable and a run's cancel as plan steps in a workspace, as the agents API does for the plan step 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

## Reasons

- **Tests the item.** Refuses an agent's enable and a run's cancel as plan steps in a workspace, as the agents API does for the plan step.
- **Real path.** The real chat runtime (`runtime/run.ts` with its tool-call loop), the workspace rules (`plan/workspace-plan-rules.ts`), propose_plan, plan_catalogue and the tool guidance, over the suite's fake model, toolset and session store; the sharing read given as the test says; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (an agent's enable or a run's cancel as a plan step is not refused in a workspace), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
