---
item: 7.272.00
test: voc-datalake/lambda/stream/src/assistant/plan/workspace-plan-rules.test.ts::a plan in a workspace that shares the deployment's data > is refused at its project create, in the server's sentence and what to tell the user
digest: 20d0bcfe5c61506e163669d575fe11112ad13f42db26adf54ed9336ba2ded9a5
verdict: ACCEPT
evaluator: voc-eval/220
author: voc-mp-e/author
sha: 2c21dbb4c
tree: 8aeb3bcae0bf64573166ed6c191eedf2101fe1ff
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/plan/workspace-plan-rules.test.ts -t '^a plan in a workspace that shares the deployment'"'"'s data > is refused at its project create, in the server'"'"'s sentence and what to tell the user$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at f1af504ab, the carry's base.

## Break

The refusal is the chat's own sentence, not the server's.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/plan/workspace-plan-rules.ts b/voc-datalake/lambda/stream/src/assistant/plan/workspace-plan-rules.ts
--- a/voc-datalake/lambda/stream/src/assistant/plan/workspace-plan-rules.ts
+++ b/voc-datalake/lambda/stream/src/assistant/plan/workspace-plan-rules.ts
@@ -36,7 +36,7 @@
 
 /** What the model reads for a refused step or write: the server's sentence, then what to say. (The stream also says
  *  the sentence itself to the user, once a run, and a later card carries it: runtime/tool-calls.ts.) */
-export const SHARED_REFUSAL = `${SHARED_UNTIL_SWITCHED} Tell the user that this cannot be done in this workspace, and why, `
+export const SHARED_REFUSAL = `This cannot be done here. Tell the user that this cannot be done in this workspace, and why, `
   + 'in those words; do not propose it again here.';
 
 /** An agent step's or write's reason in a workspace that shares: the agent rule's, without its fallback (whose project
```

## Red

```
     × is refused at its project create, in the server's sentence and what to tell the user 5ms
 Test Files  1 failed (1)
      Tests  1 failed | 8 skipped (9)
 FAIL  src/assistant/plan/workspace-plan-rules.test.ts > a plan in a workspace that shares the deployment's data > is refused at its project create, in the server's sentence and what to tell the user
AssertionError: expected false to be true // Object.is equality
- Expected
+ Received
- true
+ false
 ❯ src/assistant/plan/workspace-plan-rules.test.ts:41:62
```

The failure is the test's own expectation, shown above.

## Green

After `workspace-plan-rules.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/plan/workspace-plan-rules.test.ts > a plan in a workspace that shares the deployment's data > is refused at its project create, in the server's sentence and what to tell the user 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

```
 ✓ src/assistant/plan/workspace-plan-rules.test.ts > a plan in a workspace that shares the deployment's data > is refused at its project create, in the server's sentence and what to tell the user 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

```
 ✓ src/assistant/plan/workspace-plan-rules.test.ts > a plan in a workspace that shares the deployment's data > is refused at its project create, in the server's sentence and what to tell the user 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

## Reasons

- **Tests the item.** Is refused at its project create, in the server's sentence and what to tell the user.
- **Real path.** The real chat runtime (`runtime/run.ts` with its tool-call loop), the workspace rules (`plan/workspace-plan-rules.ts`), propose_plan, plan_catalogue and the tool guidance, over the suite's fake model, toolset and session store; the sharing read given as the test says; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the refusal is the chat's own sentence, not the server's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
