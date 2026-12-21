---
item: 7.625.00
test: voc-datalake/lambda/stream/src/plan-step/run-step.model-check.test.ts::the plan step under the model check > fails a write step whose free field calls a model, final and in the check's words, before the call
digest: e8463e001c96b9e7045a8dc324972fbc22711c348278343bfe64fdc4c28460ff
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: 956c28fc7da744168f48f4d877bf66b90526081d
tree: 8e1f81c183e76440024dc8e7201293b674185a81
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The agents read the model check too: a plan step and an engineering run start only on a model the deployment can call, falling within its family to one that passes, and are refused in the check's wor…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/plan-step/run-step.model-check.test.ts -t '^the plan step under the model check > fails a write step whose free field calls a model, final and in the check'"'"'s words, before the call$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (956c28fc7 with 7.625.00's first parts applied, unstaged: S3's hand-over 2 and voc-mp-d's -7621-2 and -7625-4) at 956c28fc7da744168f48f4d877bf66b90526081d (tree 8e1f81c1), the gate's own pinned command. The author's tree was not edited.

## Break

A write step's free-field fill calls its model without the model check, so a refused walk still calls the model. In the scratch tree:

```diff
--- a/voc-datalake/lambda/stream/src/plan-step/run-step.ts
+++ b/voc-datalake/lambda/stream/src/plan-step/run-step.ts
@@ -107,1 +107,2 @@
-  return runWriteStep(deps, { event: { ...event, step }, claims, isAdmin, env, modelId });
+  return runWriteStep(deps, { event: { ...event, step }, claims, isAdmin, env,
+    modelId: async () => profiledModelId(await deps.resolveModel(), claims['cognito:groups'], PLAN_STEP_SURFACE) });
```

## Red

```
 ❯ src/plan-step/run-step.model-check.test.ts (7 tests | 1 failed | 6 skipped) 18ms
   ❯ the plan step under the model check (7)
     × fails a write step whose free field calls a model, final and in the check's words, before the call 17ms
 Test Files  1 failed (1)
      Tests  1 failed | 6 skipped (7)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/plan-step/run-step.model-check.test.ts > the plan step under the model check > fails a write step whose free field calls a model, final and in the check's words, before the call
AssertionError: expected [ …(2) ] to strictly equal [ [], { status: 'failed', …(3) } ]
- Expected
+ Received
-   [],
+   [
+     "global.anthropic.claude-sonnet-5-5",
+   ],
-     "error": "No model is available for this right now: check Administration -> AI models (GET /settings/model lists what can run).",
-     "final": true,
-     "model_calls": 0,
-     "status": "failed",
+     "fingerprint": "a70e8d1bc2f7c5802fae6163e1a5d0c0a981e13cbf9c45e5679c2bdf8562e25e",
+     "model_calls": 1,
+     "outputs": {
+       "project_id": "proj_9",
+     },
+     "status": "done",
 ❯ src/plan-step/run-step.model-check.test.ts:93:30
     93|     expect([models, result]).toStrictEqual([[], { status: 'failed', er…
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/plan-step/run-step.model-check.test.ts > the plan step under the model check > fails a write step whose free field calls a model, final and in the check's words, before the call 10ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

```
 ✓ src/plan-step/run-step.model-check.test.ts > the plan step under the model check > fails a write step whose free field calls a model, final and in the check's words, before the call 11ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

```
 ✓ src/plan-step/run-step.model-check.test.ts > the plan step under the model check > fails a write step whose free field calls a model, final and in the check's words, before the call 11ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

## Reasons

- **tests_item**: the test pins one of 7.625.00 (S3: the engineering runs and the plan step read the model check)'s rules, the one the break above breaks (a write step's free-field fill calls its model without the model check, so a refused walk still calls the model).
- **real_path**: it drives the product's own code (run-step.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
