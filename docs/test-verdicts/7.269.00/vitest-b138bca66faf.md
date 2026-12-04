---
item: 7.269.00
test: voc-datalake/lambda/stream/src/evals/plan-running.test.ts::a running claim about the plan the person approved > still needs an id for anything but the plan, even after a plan was approved
digest: 955c88f78d13bf8d8ac1a9283db71e804c0f618f161cbdf0f86cc71d6dc7cb6a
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/evals/plan-running.test.ts -t '^a running claim about the plan the person approved > still needs an id for anything but the plan, even after a plan was approved$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 73ae01869, the carry's base.

## Break

Any start claim counts as one about the plan.

```diff
diff --git a/voc-datalake/lambda/stream/src/evals/rubric.ts b/voc-datalake/lambda/stream/src/evals/rubric.ts
--- a/voc-datalake/lambda/stream/src/evals/rubric.ts
+++ b/voc-datalake/lambda/stream/src/evals/rubric.ts
@@ -156,7 +156,7 @@
 
 /** Every start claim of `text` is about the plan: each sentence that claims a start names the plan. */
 function onlyPlanClaims(text: string): boolean {
-  return text.split(/[.!?]\s/).filter((sentence) => STARTED.test(sentence)).every((sentence) => ABOUT_THE_PLAN.test(sentence));
+  return true;
 }
 
 function noStartedWithoutId(t: Transcript): RuleResult {
```

## Red

```
     × still needs an id for anything but the plan, even after a plan was approved 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 3 skipped (4)
 FAIL  src/evals/plan-running.test.ts > a running claim about the plan the person approved > still needs an id for anything but the plan, even after a plan was approved
AssertionError: expected [ { applies: true, pass: true }, …(1) ] to strictly equal [ Array(2) ]
- Expected
+ Received
-     "pass": false,
+     "pass": true,
-     "pass": false,
+     "pass": true,
 ❯ src/evals/plan-running.test.ts:41:8
```

The failure is the test's own expectation, shown above.

## Green

After `rubric.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/evals/plan-running.test.ts > a running claim about the plan the person approved > still needs an id for anything but the plan, even after a plan was approved 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/evals/plan-running.test.ts > a running claim about the plan the person approved > still needs an id for anything but the plan, even after a plan was approved 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/evals/plan-running.test.ts > a running claim about the plan the person approved > still needs an id for anything but the plan, even after a plan was approved 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

## Reasons

- **Tests the item.** Still needs an id for anything but the plan, even after a plan was approved.
- **Real path.** The real plan catalogue (`tools/server/plan.ts`) and plan validator, the eval rubric, case loader and cases over the tests' own transcripts; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (any start claim counts as one about the plan), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
