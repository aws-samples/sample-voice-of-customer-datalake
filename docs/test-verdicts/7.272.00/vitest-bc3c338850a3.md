---
item: 7.272.00
test: voc-datalake/lambda/stream/src/assistant/runtime/run.workspace-notice.test.ts::a plan refused for a workspace that shares the deployment's data > says nothing of the kind in a workspace with its own data, where the full plan is its card
digest: f982a2a8ffbc2157c18900846d17bb6e2293b891034fcc291bd42520acb003f1
verdict: ACCEPT
evaluator: voc-eval/189
author: voc-lead-3h/b4wland
sha: f1af504ab
tree: 81fb3334cc67c1ac99a4e506a9988c65fb9bf488
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

In a workspace that still shares the deployment's data, the stream itself tells the user the server's sentence once per run when a write is refused for it, and a later card carries the same notice; nothing of the kind is said where the workspace has its own data. The chat's agent reads (list_agents, list_agent_runs, get_agent_run) read the agents API's listings as it answers them, under `items`.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/runtime/run.workspace-notice.test.ts -t '^a plan refused for a workspace that shares the deployment'"'"'s data > says nothing of the kind in a workspace with its own data, where the full plan is its card$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at f1af504ab, the carry's base.

## Break

Every card carries the notice, in a workspace with its own data too.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/runtime/tool-calls.ts b/voc-datalake/lambda/stream/src/assistant/runtime/tool-calls.ts
--- a/voc-datalake/lambda/stream/src/assistant/runtime/tool-calls.ts
+++ b/voc-datalake/lambda/stream/src/assistant/runtime/tool-calls.ts
@@ -130,7 +130,7 @@
 
 /** A later card in a run that met the refusal carries its notice ahead of its own summary. */
 function cardSummary(c: CallContext, tool: ClientToolDefinition, args: Record<string, unknown>, summary: string | undefined): string | undefined {
-  return NOTICED.has(c.ctx) ? `${WORKSPACE_NOTICE} ${summary ?? tool.summarize(args)}` : summary;
+  return `${WORKSPACE_NOTICE} ${summary ?? tool.summarize(args)}`;
 }
 
 /** A call that is answered without running anything (all error paths). */
```

## Red

```
     × says nothing of the kind in a workspace with its own data, where the full plan is its card 27ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
 FAIL  src/assistant/runtime/run.workspace-notice.test.ts > a plan refused for a workspace that shares the deployment's data > says nothing of the kind in a workspace with its own data, where the full plan is its card
AssertionError: expected true to be false // Object.is equality
- Expected
+ Received
- false
+ true
 ❯ src/assistant/runtime/run.workspace-notice.test.ts:76:78
```

The failure is the test's own expectation, shown above.

## Green

After `tool-calls.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/runtime/run.workspace-notice.test.ts > a plan refused for a workspace that shares the deployment's data > says nothing of the kind in a workspace with its own data, where the full plan is its card 24ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/assistant/runtime/run.workspace-notice.test.ts > a plan refused for a workspace that shares the deployment's data > says nothing of the kind in a workspace with its own data, where the full plan is its card 24ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/assistant/runtime/run.workspace-notice.test.ts > a plan refused for a workspace that shares the deployment's data > says nothing of the kind in a workspace with its own data, where the full plan is its card 24ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **Tests the item.** Says nothing of the kind in a workspace with its own data, where the full plan is its card.
- **Real path.** The real chat runtime (`runtime/run.ts` with its tool-call loop, `runtime/tool-calls.ts`), propose_plan and the agent read tools (`tools/server/agents.ts`), over the suite's fake model, toolset and API answers shaped as the agents API answers; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (every card carries the notice, in a workspace with its own data too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
