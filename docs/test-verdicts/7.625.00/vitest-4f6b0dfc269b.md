---
item: 7.625.00
test: voc-datalake/lambda/stream/src/plan-step/run-step.model-check.test.ts::the plan step under the model check > falls along agent_worker's own default line, which is model_config.py's agent_worker default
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/plan-step/run-step.model-check.test.ts -t '^the plan step under the model check > falls along agent_worker'"'"'s own default line, which is model_config\.py'"'"'s agent_worker default$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (956c28fc7 with 7.625.00's first parts applied, unstaged: S3's hand-over 2 and voc-mp-d's -7621-2 and -7625-4) at 956c28fc7da744168f48f4d877bf66b90526081d (tree 8e1f81c1), the gate's own pinned command. The author's tree was not edited.

## Break

model_config.py's agent_worker default is no longer the plan step's AGENT_WORKER_DEFAULT line. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/model_config.py
+++ b/voc-datalake/lambda/shared/model_config.py
@@ -413,1 +413,1 @@
-    "agent_worker": _SONNET55,
+    "agent_worker": _SONNET5,
```

## Red

```
 ❯ src/plan-step/run-step.model-check.test.ts (7 tests | 1 failed | 6 skipped) 6ms
   ❯ the plan step under the model check (7)
     × falls along agent_worker's own default line, which is model_config.py's agent_worker default 5ms
 Test Files  1 failed (1)
      Tests  1 failed | 6 skipped (7)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/plan-step/run-step.model-check.test.ts > the plan step under the model check > falls along agent_worker's own default line, which is model_config.py's agent_worker default
AssertionError: expected 'global.anthropic.claude-sonnet-5' to be 'global.anthropic.claude-sonnet-5-5' // Object.is equality
Expected: "global.anthropic.claude-sonnet-5-5"
Received: "global.anthropic.claude-sonnet-5"
 ❯ src/plan-step/run-step.model-check.test.ts:101:19
    101|     expect(value).toBe(AGENT_WORKER_DEFAULT);
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/plan-step/run-step.model-check.test.ts > the plan step under the model check > falls along agent_worker's own default line, which is model_config.py's agent_worker default 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

```
 ✓ src/plan-step/run-step.model-check.test.ts > the plan step under the model check > falls along agent_worker's own default line, which is model_config.py's agent_worker default 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

```
 ✓ src/plan-step/run-step.model-check.test.ts > the plan step under the model check > falls along agent_worker's own default line, which is model_config.py's agent_worker default 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

## Reasons

- **tests_item**: the test pins one of 7.625.00 (S3: the engineering runs and the plan step read the model check)'s rules, the one the break above breaks (model_config.py's agent_worker default is no longer the plan step's AGENT_WORKER_DEFAULT line).
- **real_path**: it drives the product's own code (model_config.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
