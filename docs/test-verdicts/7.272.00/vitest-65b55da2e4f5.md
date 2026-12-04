---
item: 7.272.00
test: voc-datalake/lambda/stream/src/assistant/tools/guidance-agent-route.test.ts::the route to an agent > names every condition that fails, not only the first, then proposes the plan without the agent
digest: ab04cdd452379f2cfbbd8e07f391da9eafe11e23262921aa3709a7bacbf3f1d1
verdict: ACCEPT
evaluator: voc-eval/190
author: voc-mp-e/author
sha: da712ce10
tree: 111ffe1a496c36b3dfb93c37d28e1878214e18e2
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/guidance-agent-route.test.ts -t '^the route to an agent > names every condition that fails, not only the first, then proposes the plan without the agent$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at e6235f5dd, the carry's base.

## Break

The agent route says to name a failing condition, not every one.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts b/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts
@@ -102,8 +102,7 @@
     + 'left out: say so, and use the plan above when the user wants the whole history), picks the recurring problem, '
     + 'may reuse a project that fits, makes personas and research, writes the PR/FAQ until the personas agree and builds and reviews the prototype (no PRD either: say so '
     + 'as above); a run that stops for a person\u2019s answer holds the wait until its timeout. Say which path you took and '
-    + 'why; when conditions fail, name every one that fails, not only the first (e.g. both "no agent runs this workflow '
-    + 'yet" and "no agent run starts in a workspace"), and propose the plan above.',
+    + 'why; when conditions fail, name it, and propose the plan above.',
   '- After an approved plan (status "executed", data.plan_id) it runs in the background and its plan card shows each '
     + 'step\u2019s result by itself as the step finishes: say it is running and offer to summarise the results when they '
     + 'are in — never say you have seen no results or ask the user to ask you to check. get_plan reads progress and '
```

## Red

```
     × names every condition that fails, not only the first, then proposes the plan without the agent 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
 FAIL  src/assistant/tools/guidance-agent-route.test.ts > the route to an agent > names every condition that fails, not only the first, then proposes the plan without the agent
AssertionError: expected '- Route that request to an agent when…' to contain 'when conditions fail, name every one …'
Expected: "when conditions fail, name every one that fails, not only the first"
Received: "- Route that request to an agent when one fits: before proposing the plan, plan_lookup {tool: "list_agents", args: {}}, plan_lookup {tool: "get_workflow", args: {workflow_id: <its workflow_id>}} and plan_lookup {tool: "get_metrics", args: {metric: "sources", days: 30}}. An agent fits when ALL hold: the user is an administrator (run_agent is theirs); its workflow is Reviews → Prototype (steps aggregate_reviews, select_or_create_project, generate_personas, deep_research, write_prfaq, build_prototype; the default Autonomous Product: a run you start works while it is disabled); its scope (all reviews, or categories) holds no source of another product in that window (else it would pick their problems); its project will be the user’s (output public, or the user says it is their agent: ask, as a private agent’s run and project are its owner’s); and the chat is not in a workspace (no agent run starts in one: propose_plan refuses it). Then the plan is the imports as above, then run_agent {agent_id} after every import wait and an agent_run wait on its run (run_id "{{sN.run_id}}", the same agent_id, timeout_minutes 240), with no choosing step or jobs of your own; title the run step with the agent’s name and what it does (e.g. "Autonomous Product: pick the top problem, then personas, research, a PR/FAQ and a prototype"). The agent reads the reviews of the last 30 days by review date, unless its aggregate_reviews step sets days (older imported reviews are left out: say so, and use the plan above when the user wants the whole history), picks the recurring problem, may reuse a project that fits, makes personas and research, writes the PR/FAQ until the personas agree and builds and reviews the prototype (no PRD either: say so as above); a run that stops for a person’s answer holds the wait until its timeout. Say which path you took and why; when conditions fail, name it, and propose the plan above."
 ❯ src/assistant/tools/guidance-agent-route.test.ts:58:19
```

The failure is the test's own expectation, shown above.

## Green

After `guidance.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/tools/guidance-agent-route.test.ts > the route to an agent > names every condition that fails, not only the first, then proposes the plan without the agent 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/assistant/tools/guidance-agent-route.test.ts > the route to an agent > names every condition that fails, not only the first, then proposes the plan without the agent 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/assistant/tools/guidance-agent-route.test.ts > the route to an agent > names every condition that fails, not only the first, then proposes the plan without the agent 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **Tests the item.** Names every condition that fails, not only the first, then proposes the plan without the agent.
- **Real path.** The real chat runtime (`runtime/run.ts` with its tool-call loop), the workspace rules (`plan/workspace-plan-rules.ts`), propose_plan, plan_catalogue and the tool guidance, over the suite's fake model, toolset and session store; the sharing read given as the test says; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the agent route says to name a failing condition, not every one), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
