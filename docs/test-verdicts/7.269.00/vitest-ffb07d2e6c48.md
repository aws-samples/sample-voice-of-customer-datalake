---
item: 7.269.00
test: voc-datalake/lambda/stream/src/assistant/tools/server/plan-calls.test.ts::plan_catalogue writes each line as the call it is > says once, above the list, that a read tool is reached only through plan_lookup
digest: 92f9f4e7fef04dd26303b51621890a579e823ad7a36d9ad20201be3fde356c26
verdict: ACCEPT
evaluator: voc-eval/183
author: voc-mp-c/author
sha: 73ae01869
tree: c121c738d71adff4bf9911e2b5a8ff0c27d475a7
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/server/plan-calls.test.ts -t '^plan_catalogue writes each line as the call it is > says once, above the list, that a read tool is reached only through plan_lookup$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 73ae01869, the carry's base.

## Break

The reach rule is said below the tool list.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts b/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts
@@ -159,7 +159,7 @@
   ), (input, ctx) => {
     parseToolInput(z.object({}).strict(), input);
     const lines = plannableTools(catalogue(), ctx.isAdmin).map(catalogueLine);
-    return Promise.resolve({ content: `${PLAN_RULES}\n\n${REACH_RULE}\nTools:\n${lines.join('\n')}` });
+    return Promise.resolve({ content: `${PLAN_RULES}\n\nTools:\n${lines.join('\n')}\n${REACH_RULE}` });
   });
 }
 
```

## Red

```
     × says once, above the list, that a read tool is reached only through plan_lookup 10ms
 Test Files  1 failed (1)
      Tests  1 failed | 3 skipped (4)
 FAIL  src/assistant/tools/server/plan-calls.test.ts > plan_catalogue writes each line as the call it is > says once, above the list, that a read tool is reached only through plan_lookup
AssertionError: expected { once: 1, above: false } to strictly equal { once: 1, above: true }
- Expected
+ Received
-   "above": true,
+   "above": false,
 ❯ src/assistant/tools/server/plan-calls.test.ts:42:107
```

The failure is the test's own expectation, shown above.

## Green

After `plan.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/tools/server/plan-calls.test.ts > plan_catalogue writes each line as the call it is > says once, above the list, that a read tool is reached only through plan_lookup 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/assistant/tools/server/plan-calls.test.ts > plan_catalogue writes each line as the call it is > says once, above the list, that a read tool is reached only through plan_lookup 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/assistant/tools/server/plan-calls.test.ts > plan_catalogue writes each line as the call it is > says once, above the list, that a read tool is reached only through plan_lookup 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

## Reasons

- **Tests the item.** Says once, above the list, that a read tool is reached only through plan_lookup.
- **Real path.** The real plan catalogue (`tools/server/plan.ts`) and plan validator, the eval rubric, case loader and cases over the tests' own transcripts; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the reach rule is said below the tool list), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
