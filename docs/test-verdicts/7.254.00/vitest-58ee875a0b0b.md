---
item: 7.254.00
test: voc-datalake/lambda/stream/src/assistant/plan/agent-route-rules.test.ts::a plan that runs an agent, proposed in a workspace > is refused at its run_agent step and its agent_run wait, naming the plan to propose instead
digest: 1b847db4f8681a5c360c0dc8b4a0679020d86fccf564f58c69f79cd5bb6f3a66
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: 07e3d7e4e
tree: 5f4804ab825faa83421cbbd97a6b4482f40a01e1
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/plan/agent-route-rules.test.ts -t '^a plan that runs an agent, proposed in a workspace > is refused at its run_agent step and its agent_run wait, naming the plan to propose instead$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at fef617845, the carry's base.

## Break

An agent_run wait is taken in a workspace (only the run_agent step is refused).

```diff
--- a/voc-datalake/lambda/stream/src/assistant/plan/agent-route-rules.ts
+++ b/voc-datalake/lambda/stream/src/assistant/plan/agent-route-rules.ts
@@ -1,1 +1,1 @@
-  return (step.kind === 'write' && AGENT_WORKSPACE_WRITES.includes(step.write.tool))
-    || (step.kind === 'wait' && step.wait.for === 'agent_run');
+  return (step.kind === 'write' && AGENT_WORKSPACE_WRITES.includes(step.write.tool));
```

## Red

```
   → expected [ { step: 's11', …(2) } ] to strictly equal [ { step: 's11', …(2) }, …(1) ]
 FAIL  src/assistant/plan/agent-route-rules.test.ts > a plan that runs an agent, proposed in a workspace > is refused at its run_agent step and its agent_run wait, naming the plan to propose instead
AssertionError: expected [ { step: 's11', …(2) } ] to strictly equal [ { step: 's11', …(2) }, …(1) ]
- Expected
+ Received
     30|     expect(workspaceAgentErrors(parsed(), WORKSPACE)).toStrictEqual([
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ src/assistant/plan/agent-route-rules.test.ts > a plan that runs an agent, proposed in a workspace > is refused at its run_agent step and its agent_run wait, naming the plan to propose instead 6ms
Test Files  1 passed (1)
Tests  1 passed | 4 skipped (5)
```

```
✓ src/assistant/plan/agent-route-rules.test.ts > a plan that runs an agent, proposed in a workspace > is refused at its run_agent step and its agent_run wait, naming the plan to propose instead 6ms
Test Files  1 passed (1)
Tests  1 passed | 4 skipped (5)
```

```
✓ src/assistant/plan/agent-route-rules.test.ts > a plan that runs an agent, proposed in a workspace > is refused at its run_agent step and its agent_run wait, naming the plan to propose instead 6ms
Test Files  1 passed (1)
Tests  1 passed | 4 skipped (5)
```

## Reasons

- **Tests the item.** Is refused at its run_agent step and its agent_run wait, naming the plan to propose instead.
- **Real path.** The real guidance builder, the agent-route rule and propose_plan's validate over the catalogue; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (an agent_run wait is taken in a workspace (only the run_agent step is refused)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.

- **Re-recorded** by voc-eval2/1 on voc-lead's train 29 (at e1b8b3850) as 7.254.00, taken for voc-eval (its 16:0x ask, voc-lead's 15:33 split): the same rule's break refitted to today's code, as 3g3-r2c (7.472.00) moved the agent rule and its call.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 32 (at 07e3d7e4e, staged tree 5f4804ab) as 7.254.00: 7.484.00's trim of this test's file moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's.
