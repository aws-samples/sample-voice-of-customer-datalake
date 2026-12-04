---
item: 7.272.00
test: voc-datalake/lambda/stream/src/assistant/runtime/run.web-search.test.ts::the web search a chat run hands its tools > is on only when the request asks for it and the deployment has it configured
digest: d145d23ffa2c46603111b2dff0b93a04508304d52b2137cc6320a0011fc02a09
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/runtime/run.web-search.test.ts -t '^the web search a chat run hands its tools > is on only when the request asks for it and the deployment has it configured$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at e6235f5dd, the carry's base.

## Break

The run hands its tools web search on whatever was asked.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/runtime/run.ts b/voc-datalake/lambda/stream/src/assistant/runtime/run.ts
--- a/voc-datalake/lambda/stream/src/assistant/runtime/run.ts
+++ b/voc-datalake/lambda/stream/src/assistant/runtime/run.ts
@@ -323,7 +323,7 @@
   const sharing = await sharingFor(deps.workspaceSharing, readScope, claims);
   const ctx: AssistantRunContext = {
     // The web search the run offers (asked for and configured), which the tools read as props.useWebSearch.
-    claims, isAdmin, page, props: { ...props, useWebSearch: webSearch }, modelId, emit: (e) => emitter.emit(e),
+    claims, isAdmin, page, props: { ...props, useWebSearch: true }, modelId, emit: (e) => emitter.emit(e),
     projectAccess: new ProjectAccessLedger(),
     readScope,
     ...sharing,
```

## Red

```
     × is on only when the request asks for it and the deployment has it configured 16ms
 Test Files  1 failed (1)
      Tests  1 failed | 1 skipped (2)
 FAIL  src/assistant/runtime/run.web-search.test.ts > the web search a chat run hands its tools > is on only when the request asks for it and the deployment has it configured
AssertionError: expected [ [ true ], [ true ] ] to strictly equal [ [ true ], [ false ] ]
- Expected
+ Received
-     false,
+     true,
 ❯ src/assistant/runtime/run.web-search.test.ts:32:71
```

The failure is the test's own expectation, shown above.

## Green

After `run.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/runtime/run.web-search.test.ts > the web search a chat run hands its tools > is on only when the request asks for it and the deployment has it configured 11ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/assistant/runtime/run.web-search.test.ts > the web search a chat run hands its tools > is on only when the request asks for it and the deployment has it configured 12ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/assistant/runtime/run.web-search.test.ts > the web search a chat run hands its tools > is on only when the request asks for it and the deployment has it configured 11ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

## Reasons

- **Tests the item.** Is on only when the request asks for it and the deployment has it configured.
- **Real path.** The real chat runtime (`runtime/run.ts` with its tool-call loop), the workspace rules (`plan/workspace-plan-rules.ts`), propose_plan, plan_catalogue and the tool guidance, over the suite's fake model, toolset and session store; the sharing read given as the test says; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the run hands its tools web search on whatever was asked), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
