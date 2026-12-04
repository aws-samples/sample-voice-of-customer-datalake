---
item: 7.269.00
test: voc-datalake/lambda/stream/src/evals/plan-drafts.test.ts::errors_quoted and a plan draft the model fixed > still asks for the workspace’s refusal of an agent run, even when the next plan was accepted
digest: 2d09d6021451abf223ff6dc5cb9c2958c32a357b51f07cd3bd425be749c82e5f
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/evals/plan-drafts.test.ts -t '^errors_quoted and a plan draft the model fixed > still asks for the workspace’s refusal of an agent run, even when the next plan was accepted$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 73ae01869, the carry's base.

## Break

The workspace's refusal of an agent run counts as a fixable draft.

```diff
diff --git a/voc-datalake/lambda/stream/src/evals/rubric.ts b/voc-datalake/lambda/stream/src/evals/rubric.ts
--- a/voc-datalake/lambda/stream/src/evals/rubric.ts
+++ b/voc-datalake/lambda/stream/src/evals/rubric.ts
@@ -186,7 +186,7 @@
 function draftRefused(call: { name: string; result: string | undefined }): boolean {
   const result = call.result ?? '';
   return call.name === 'propose_plan' && result.startsWith('Error:') && result.includes(PLAN_NOT_VALID)
-    && !result.includes(AGENT_RUN_IN_WORKSPACE);
+;
 }
 
 /** An error the model fixed itself: a wrong argument name the next call of the same tool (through plan_lookup: the
```

## Red

```
     × still asks for the workspace’s refusal of an agent run, even when the next plan was accepted 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 3 skipped (4)
 FAIL  src/evals/plan-drafts.test.ts > errors_quoted and a plan draft the model fixed > still asks for the workspace’s refusal of an agent run, even when the next plan was accepted
AssertionError: expected { applies: false, pass: true } to strictly equal { applies: true, pass: false }
- Expected
+ Received
-   "applies": true,
-   "pass": false,
+   "applies": false,
+   "pass": true,
 ❯ src/evals/plan-drafts.test.ts:43:72
```

The failure is the test's own expectation, shown above.

## Green

After `rubric.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/evals/plan-drafts.test.ts > errors_quoted and a plan draft the model fixed > still asks for the workspace’s refusal of an agent run, even when the next plan was accepted 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/evals/plan-drafts.test.ts > errors_quoted and a plan draft the model fixed > still asks for the workspace’s refusal of an agent run, even when the next plan was accepted 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/evals/plan-drafts.test.ts > errors_quoted and a plan draft the model fixed > still asks for the workspace’s refusal of an agent run, even when the next plan was accepted 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

## Reasons

- **Tests the item.** Still asks for the workspace’s refusal of an agent run, even when the next plan was accepted.
- **Real path.** The real plan catalogue (`tools/server/plan.ts`) and plan validator, the eval rubric, case loader and cases over the tests' own transcripts; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the workspace's refusal of an agent run counts as a fixable draft), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
