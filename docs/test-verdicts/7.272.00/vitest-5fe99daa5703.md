---
item: 7.272.00
test: voc-datalake/lambda/stream/src/assistant/plan/workspace-plan-rules.test.ts::a plan in a workspace that shares the deployment's data > names the writes that land in the deployment's shared rows, each plan write a plan step can make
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/plan/workspace-plan-rules.test.ts -t '^a plan in a workspace that shares the deployment'"'"'s data > names the writes that land in the deployment'"'"'s shared rows, each plan write a plan step can make$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at f1af504ab, the carry's base.

## Break

A participant list's people are not among the direct writes refused.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/plan/workspace-plan-rules.ts b/voc-datalake/lambda/stream/src/assistant/plan/workspace-plan-rules.ts
--- a/voc-datalake/lambda/stream/src/assistant/plan/workspace-plan-rules.ts
+++ b/voc-datalake/lambda/stream/src/assistant/plan/workspace-plan-rules.ts
@@ -26,7 +26,7 @@
 export const SHARED_PLAN_WRITES: readonly string[] = ['create_project', 'create_agent', 'create_workflow', 'duplicate_workflow'];
 
 /** The direct (card) writes it refuses: the plan's, and the participant writes that are never plan steps. */
-export const SHARED_DIRECT_WRITES: readonly string[] = [...SHARED_PLAN_WRITES, 'create_participant_list', 'add_participants'];
+export const SHARED_DIRECT_WRITES: readonly string[] = [...SHARED_PLAN_WRITES, 'create_participant_list'];
 
 /** What the model reads for a refused step or write: the server's sentence, then what to say. */
 export const SHARED_REFUSAL = `${SHARED_UNTIL_SWITCHED} Tell the user that this cannot be done in this workspace, and why, `
```

## Red

```
     × names the writes that land in the deployment's shared rows, each plan write a plan step can make 5ms
 Test Files  1 failed (1)
      Tests  1 failed | 7 skipped (8)
 FAIL  src/assistant/plan/workspace-plan-rules.test.ts > a plan in a workspace that shares the deployment's data > names the writes that land in the deployment's shared rows, each plan write a plan step can make
AssertionError: expected [ 'create_project', …(4) ] to strictly equal [ 'create_project', …(5) ]
- Expected
+ Received
-   "add_participants",
 ❯ src/assistant/plan/workspace-plan-rules.test.ts:47:34
```

The failure is the test's own expectation, shown above.

## Green

After `workspace-plan-rules.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/plan/workspace-plan-rules.test.ts > a plan in a workspace that shares the deployment's data > names the writes that land in the deployment's shared rows, each plan write a plan step can make 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

```
 ✓ src/assistant/plan/workspace-plan-rules.test.ts > a plan in a workspace that shares the deployment's data > names the writes that land in the deployment's shared rows, each plan write a plan step can make 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

```
 ✓ src/assistant/plan/workspace-plan-rules.test.ts > a plan in a workspace that shares the deployment's data > names the writes that land in the deployment's shared rows, each plan write a plan step can make 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

## Reasons

- **Tests the item.** Names the writes that land in the deployment's shared rows, each plan write a plan step can make.
- **Real path.** The real chat runtime (`runtime/run.ts` with its tool-call loop), the workspace rules (`plan/workspace-plan-rules.ts`), propose_plan, plan_catalogue and the tool guidance, over the suite's fake model, toolset and session store; the sharing read given as the test says; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a participant list's people are not among the direct writes refused), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
