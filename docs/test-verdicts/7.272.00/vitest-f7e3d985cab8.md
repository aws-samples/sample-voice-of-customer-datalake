---
item: 7.272.00
test: voc-datalake/lambda/stream/src/assistant/tools/server/agents-listings.test.ts::the chat's agent reads, over the agents API's own answers > list_agent_runs and get_agent_run read the runs and the events the API answers as items
digest: 02580d14468b80833b941c4d518a775a65941f618d77a71b405a3946990527fe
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/server/agents-listings.test.ts -t '^the chat'"'"'s agent reads, over the agents API'"'"'s own answers > list_agent_runs and get_agent_run read the runs and the events the API answers as items$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at f1af504ab, the carry's base.

## Break

list_agent_runs reads the runs under `runs`, not the API's `items`.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/server/agents.ts b/voc-datalake/lambda/stream/src/assistant/tools/server/agents.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/server/agents.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/server/agents.ts
@@ -148,7 +148,7 @@
     const agentId = resolveId(args.agent_id, ctx.page.agentId, 'agent_id');
     const limit = args.limit ?? DEFAULT_RUNS;
     const body = await getter(deps, ctx)(`/agents/${seg(agentId)}/runs`, '/agents/{id}/runs', { id: agentId }, { limit });
-    const runs = recordsAt(body, 'items').slice(0, limit);
+    const runs = recordsAt(body, 'runs').slice(0, limit);
     return { content: jsonResult({ agent_id: agentId, returned: runs.length, runs: runs.map((run) => pick(run, RUN_FIELDS, 500)) }) };
   });
 }
```

## Red

```
     × list_agent_runs and get_agent_run read the runs and the events the API answers as items 12ms
 Test Files  1 failed (1)
      Tests  1 failed | 1 skipped (2)
 FAIL  src/assistant/tools/server/agents-listings.test.ts > the chat's agent reads, over the agents API's own answers > list_agent_runs and get_agent_run read the runs and the events the API answers as items
AssertionError: expected { agent_id: 'ag_bug', …(2) } to match object { runs: [ { run_id: 'ar_1' } ] }
- Expected
+ Received
-   "runs": [
-     {
-       "run_id": "ar_1",
-     },
-   ],
+   "runs": [],
 ❯ src/assistant/tools/server/agents-listings.test.ts:28:18
```

The failure is the test's own expectation, shown above.

## Green

After `agents.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/tools/server/agents-listings.test.ts > the chat's agent reads, over the agents API's own answers > list_agent_runs and get_agent_run read the runs and the events the API answers as items 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/assistant/tools/server/agents-listings.test.ts > the chat's agent reads, over the agents API's own answers > list_agent_runs and get_agent_run read the runs and the events the API answers as items 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/assistant/tools/server/agents-listings.test.ts > the chat's agent reads, over the agents API's own answers > list_agent_runs and get_agent_run read the runs and the events the API answers as items 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

## Reasons

- **Tests the item.** List_agent_runs and get_agent_run read the runs and the events the API answers as items.
- **Real path.** The real chat runtime (`runtime/run.ts` with its tool-call loop, `runtime/tool-calls.ts`), propose_plan and the agent read tools (`tools/server/agents.ts`), over the suite's fake model, toolset and API answers shaped as the agents API answers; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (list_agent_runs reads the runs under `runs`, not the API's `items`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
