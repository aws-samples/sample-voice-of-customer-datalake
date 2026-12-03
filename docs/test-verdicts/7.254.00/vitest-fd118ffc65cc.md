---
item: 7.254.00
test: voc-datalake/lambda/stream/src/assistant/plan/agent-route-rules.test.ts::a plan that runs an agent, proposed in a workspace > comes back from propose_plan as errors in a workspace, and as the plan to approve outside one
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/plan/agent-route-rules.test.ts -t '^a plan that runs an agent, proposed in a workspace > comes back from propose_plan as errors in a workspace, and as the plan to approve outside one$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at fef617845, the carry's base.

## Break

propose_plan does not check a plan's agent steps against the workspace.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/client/plan.ts b/voc-datalake/lambda/stream/src/assistant/tools/client/plan.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/client/plan.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/client/plan.ts
@@ -63,7 +63,7 @@
       });
       if (!result.ok) return { ok: false, error: errorText(result.errors) };
       // In a workspace no agent run starts: refused before the card (plan/agent-route-rules.ts).
-      const refused = workspaceAgentErrors(result.plan, ctx.claims['voc:workspace']);
+      const refused: ReturnType<typeof workspaceAgentErrors> = [];
       return refused.length === 0 ? { ok: true, args: result.plan } : { ok: false, error: errorText(refused) };
     },
     summarize(args) {
```

## Red

```
     × comes back from propose_plan as errors in a workspace, and as the plan to approve outside one 17ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
 FAIL  src/assistant/plan/agent-route-rules.test.ts > a plan that runs an agent, proposed in a workspace > comes back from propose_plan as errors in a workspace, and as the plan to approve outside one
AssertionError: expected '' to contain 'no agent run starts in a workspace ye…'
- Expected
+ Received
- no agent run starts in a workspace yet: propose the plan without the agent (the imports, a choosing step, then the project and its jobs)
 ❯ src/assistant/plan/agent-route-rules.test.ts:42:43
```

The failure is the test's own expectation, shown above.

## Green

After `plan.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/plan/agent-route-rules.test.ts > a plan that runs an agent, proposed in a workspace > comes back from propose_plan as errors in a workspace, and as the plan to approve outside one 33ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/assistant/plan/agent-route-rules.test.ts > a plan that runs an agent, proposed in a workspace > comes back from propose_plan as errors in a workspace, and as the plan to approve outside one 17ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/assistant/plan/agent-route-rules.test.ts > a plan that runs an agent, proposed in a workspace > comes back from propose_plan as errors in a workspace, and as the plan to approve outside one 28ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **Tests the item.** Comes back from propose_plan as errors in a workspace, and as the plan to approve outside one.
- **Real path.** The real guidance builder, the agent-route rule and propose_plan's validate over the catalogue; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (propose_plan does not check a plan's agent steps against the workspace), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
