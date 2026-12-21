---
item: 7.624.00
test: voc-datalake/lambda/stream/src/bedrock/model-pick.test.ts::the shared cases (model_pick_cases.json), as Python runs them > a custom model the check does not hold: usable, not checked; it has no line
digest: 7511fe1884e3c7b155484e7ac716e63de2eae146ddc8b2a49972eaddade5381b
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: d66fc1a34e114f0db112ab4bc4d27409d4fd64fd
tree: 25887c961b6240a9060217009c6c052f3427e417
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/bedrock/model-pick.test.ts -t '^the shared cases \(model_pick_cases\.json\), as Python runs them > a custom model the check does not hold: usable, not checked; it has no line$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (d66fc1a34 with S2b and voc-mp-d's parts 1-3 applied, unstaged; the ingestor's handler.py merged, 2d53db92) at d66fc1a34e114f0db112ab4bc4d27409d4fd64fd (tree 25887c96), the gate's own pinned command. The author's tree was not edited.

## Break

A model the check does not hold (a custom one) is no longer usable: only a held model that passes is. In the scratch tree:

```diff
--- a/voc-datalake/lambda/stream/src/bedrock/model-pick.ts
+++ b/voc-datalake/lambda/stream/src/bedrock/model-pick.ts
@@ -111,1 +111,1 @@
-  return verdicts === undefined || !Object.hasOwn(verdicts, modelId) || verdicts[modelId] === true;
+  return verdicts === undefined || verdicts[modelId] === true;
```

## Red

```
 ❯ src/bedrock/model-pick.test.ts (37 tests | 1 failed | 36 skipped) 6ms
   ❯ the shared cases (model_pick_cases.json), as Python runs them (32)
     × a custom model the check does not hold: usable, not checked; it has no line 5ms
 Test Files  1 failed (1)
      Tests  1 failed | 36 skipped (37)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/bedrock/model-pick.test.ts > the shared cases (model_pick_cases.json), as Python runs them > a custom model the check does not hold: usable, not checked; it has no line
AssertionError: expected [] to strictly equal [ …(2) ]
- Expected
+ Received
- [
-   "arn:aws:bedrock:us-east-1:111111111111:imported-model/example",
-   "global.anthropic.claude-sonnet-5",
- ]
+ []
 ❯ src/bedrock/model-pick.test.ts:52:36
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/bedrock/model-pick.test.ts > the shared cases (model_pick_cases.json), as Python runs them > a custom model the check does not hold: usable, not checked; it has no line 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 36 skipped (37)
```

```
 ✓ src/bedrock/model-pick.test.ts > the shared cases (model_pick_cases.json), as Python runs them > a custom model the check does not hold: usable, not checked; it has no line 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 36 skipped (37)
```

```
 ✓ src/bedrock/model-pick.test.ts > the shared cases (model_pick_cases.json), as Python runs them > a custom model the check does not hold: usable, not checked; it has no line 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 36 skipped (37)
```

## Reasons

- **tests_item**: the test pins one of 7.624.00 (S2b: the chat and the assistant's runs read the model check)'s rules, the one the break above breaks (a model the check does not hold (a custom one) is no longer usable: only a held model that passes is).
- **real_path**: it drives the product's own code (model-pick.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
