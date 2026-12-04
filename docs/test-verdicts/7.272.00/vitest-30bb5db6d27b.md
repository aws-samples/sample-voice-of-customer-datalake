---
item: 7.272.00
test: voc-datalake/lambda/stream/src/assistant/tools/server/plan.test.ts::plan_catalogue > lists web_search only while web search is on, as plan_lookup refuses it otherwise
digest: beeb984a3bcdc854d5e5a4f6ba2e1f216975df753add8953f7d7b4bca64f3ef2
verdict: ACCEPT
evaluator: voc-eval/185
author: voc-mp-e/author
sha: e6235f5dd
tree: a5c8783a744eed214e52252d87097fc487c96ab1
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/server/plan.test.ts -t '^plan_catalogue > lists web_search only while web search is on, as plan_lookup refuses it otherwise$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at e6235f5dd, the carry's base.

## Break

plan_catalogue lists web_search while web search is off too.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts b/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts
@@ -151,7 +151,7 @@
 /** What plan_catalogue lists for this conversation: the plannable tools, without web_search while web search is off
  * (plan_lookup refuses it then, so listing it only invites a lookup that fails). */
 function catalogueFor(catalogue: readonly AssistantToolDefinition[], ctx: AssistantRunContext): AssistantToolDefinition[] {
-  return plannableTools(catalogue, ctx.isAdmin).filter((tool) => tool.name !== 'web_search' || ctx.props.useWebSearch === true);
+  return plannableTools(catalogue, ctx.isAdmin);
 }
 
 function catalogueTool(catalogue: CatalogueSource): ServerToolDefinition {
```

## Red

```
     × lists web_search only while web search is on, as plan_lookup refuses it otherwise 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 16 skipped (17)
 FAIL  src/assistant/tools/server/plan.test.ts > plan_catalogue > lists web_search only while web search is on, as plan_lookup refuses it otherwise
AssertionError: expected [ true, true ] to strictly equal [ false, true ]
- Expected
+ Received
-   false,
+   true,
 ❯ src/assistant/tools/server/plan.test.ts:32:53
```

The failure is the test's own expectation, shown above.

## Green

After `plan.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/tools/server/plan.test.ts > plan_catalogue > lists web_search only while web search is on, as plan_lookup refuses it otherwise 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 16 skipped (17)
```

```
 ✓ src/assistant/tools/server/plan.test.ts > plan_catalogue > lists web_search only while web search is on, as plan_lookup refuses it otherwise 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 16 skipped (17)
```

```
 ✓ src/assistant/tools/server/plan.test.ts > plan_catalogue > lists web_search only while web search is on, as plan_lookup refuses it otherwise 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 16 skipped (17)
```

## Reasons

- **Tests the item.** Lists web_search only while web search is on, as plan_lookup refuses it otherwise.
- **Real path.** The real chat runtime (`runtime/run.ts` with its tool-call loop), the workspace rules (`plan/workspace-plan-rules.ts`), propose_plan, plan_catalogue and the tool guidance, over the suite's fake model, toolset and session store; the sharing read given as the test says; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (plan_catalogue lists web_search while web search is off too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
