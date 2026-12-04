---
item: 7.269.00
test: voc-datalake/lambda/stream/src/assistant/tools/server/plan-calls.test.ts::plan_catalogue writes each line as the call it is > shows a read tool as its plan_lookup call
digest: aecf046403c778ab7ab53bb9c8ce27c1789a730f6302c9ba5ff953bdd2d1ee74
verdict: ACCEPT
evaluator: voc-eval/190
author: voc-mp-c/author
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

plan_catalogue writes each tool's line as the call that reaches it (a read as its plan_lookup call, a write as the plan step that names it), says once above the list that a read is reached only through plan_lookup, and shows one complete choosing plan the validator accepts; the eval's errors_quoted leaves out a refused plan draft a later accepted propose_plan replaced (not the workspace's refusal of an agent run), a running claim about the plan is grounded by the plan the person approved before it, and the Android cases give the package or ask for it first (package_asked_first).

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/server/plan-calls.test.ts -t '^plan_catalogue writes each line as the call it is > shows a read tool as its plan_lookup call$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 73ae01869, the carry's base.

## Break

A read tool's line shows its call without plan_lookup.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts b/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts
@@ -79,7 +79,7 @@
  */
 function callOf(tool: AssistantToolDefinition): string {
   const call = `{tool: "${tool.name}", args: ${argumentsOf(tool)}}`;
-  return tool.kind === 'server' ? `call: plan_lookup ${call}` : `step: {pack: "${tool.pack}", kind: "write", write: ${call}}`;
+  return tool.kind === 'server' ? call : `step: {pack: "${tool.pack}", kind: "write", write: ${call}}`;
 }
 
 function catalogueLine(tool: AssistantToolDefinition): string {
```

## Red

```
     × shows a read tool as its plan_lookup call 11ms
 Test Files  1 failed (1)
      Tests  1 failed | 3 skipped (4)
 FAIL  src/assistant/tools/server/plan-calls.test.ts > plan_catalogue writes each line as the call it is > shows a read tool as its plan_lookup call
AssertionError: expected [ …(2) ] to strictly equal [ …(2) ]
- Expected
+ Received
-   "call: plan_lookup {tool: \"find_app_store_app\", args: {name, platforms?, country?}}",
-   "call: plan_lookup {tool: \"list_scrapers\", args: {}}",
+   "{tool: \"find_app_store_app\", args: {name, platforms?, country?}}",
+   "{tool: \"list_scrapers\", args: {}}",
 ❯ src/assistant/tools/server/plan-calls.test.ts:30:8
```

The failure is the test's own expectation, shown above.

## Green

After `plan.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/tools/server/plan-calls.test.ts > plan_catalogue writes each line as the call it is > shows a read tool as its plan_lookup call 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/assistant/tools/server/plan-calls.test.ts > plan_catalogue writes each line as the call it is > shows a read tool as its plan_lookup call 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/assistant/tools/server/plan-calls.test.ts > plan_catalogue writes each line as the call it is > shows a read tool as its plan_lookup call 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

## Reasons

- **Tests the item.** Shows a read tool as its plan_lookup call.
- **Real path.** The real plan catalogue (`tools/server/plan.ts`) and plan validator, the eval rubric, case loader and cases over the tests' own transcripts; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a read tool's line shows its call without plan_lookup), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
