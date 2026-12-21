---
item: 7.624.00
test: voc-datalake/lambda/stream/src/assistant/runtime/run.model-check.test.ts::runAssistant — the model check > logs a refused run at info, as a designed refusal, never as a failed run
digest: 2258b5c4b2f6e38a1df59fdef55b0d9644f5b1f2bd7be7571ea5f6f948e9e9b6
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

Two importer data-loss fixes: the web reviews ingestor keeps a later page's reviews when a page fails, and no ingestor's watermark moves before the reviews it covers are sent.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/runtime/run.model-check.test.ts -t '^runAssistant — the model check > logs a refused run at info, as a designed refusal, never as a failed run$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (d66fc1a34 with S2b and voc-mp-d's parts 1-3 applied, unstaged; the ingestor's handler.py merged, 2d53db92) at d66fc1a34e114f0db112ab4bc4d27409d4fd64fd (tree 25887c96), the gate's own pinned command. The author's tree was not edited.

## Break

A run the model check refuses is logged at error, as a failed run, instead of at info. In the scratch tree:

```diff
--- a/voc-datalake/lambda/stream/src/assistant/runtime/run.ts
+++ b/voc-datalake/lambda/stream/src/assistant/runtime/run.ts
@@ -468,1 +468,1 @@
-    console.info(`Assistant run refused: ${name} (no model of its walk passes the model check)`);
+    console.error(`Assistant run refused: ${name} (no model of its walk passes the model check)`);
```

## Red

```
 ❯ src/assistant/runtime/run.model-check.test.ts (9 tests | 1 failed | 8 skipped) 12ms
   ❯ runAssistant — the model check (9)
     × logs a refused run at info, as a designed refusal, never as a failed run 11ms
 Test Files  1 failed (1)
      Tests  1 failed | 8 skipped (9)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/assistant/runtime/run.model-check.test.ts > runAssistant — the model check > logs a refused run at info, as a designed refusal, never as a failed run
AssertionError: expected [ [], …(1) ] to strictly equal [ …(2) ]
- Expected
+ Received
+   [],
-   [],
 ❯ src/assistant/runtime/run.model-check.test.ts:71:60
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/assistant/runtime/run.model-check.test.ts > runAssistant — the model check > logs a refused run at info, as a designed refusal, never as a failed run 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

```
 ✓ src/assistant/runtime/run.model-check.test.ts > runAssistant — the model check > logs a refused run at info, as a designed refusal, never as a failed run 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

```
 ✓ src/assistant/runtime/run.model-check.test.ts > runAssistant — the model check > logs a refused run at info, as a designed refusal, never as a failed run 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

## Reasons

- **tests_item**: the test pins one of 7.624.00 (S2b: the chat and the assistant's runs read the model check)'s rules, the one the break above breaks (a run the model check refuses is logged at error, as a failed run, instead of at info).
- **real_path**: it drives the product's own code (run.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 8e1f81c1 at 956c28fc7da744168f48f4d877bf66b90526081d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
