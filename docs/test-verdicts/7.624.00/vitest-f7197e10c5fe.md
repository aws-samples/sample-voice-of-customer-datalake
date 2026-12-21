---
item: 7.624.00
test: voc-datalake/lambda/stream/src/assistant/runtime/run.model-check.test.ts::runAssistant — the model check > moves a pick off the default's line onto the chat default's line, not its own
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/runtime/run.model-check.test.ts -t '^runAssistant — the model check > moves a pick off the default'"'"'s line onto the chat default'"'"'s line, not its own$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (d66fc1a34 with S2b and voc-mp-d's parts 1-3 applied, unstaged; the ingestor's handler.py merged, 2d53db92) at d66fc1a34e114f0db112ab4bc4d27409d4fd64fd (tree 25887c96), the gate's own pinned command. The author's tree was not edited.

## Break

A pick that stopped passing falls onto its own model line, not the chat default's line. In the scratch tree:

```diff
--- a/voc-datalake/lambda/stream/src/bedrock/model-fallback.ts
+++ b/voc-datalake/lambda/stream/src/bedrock/model-fallback.ts
@@ -85,1 +85,1 @@
-  return walk(primary, fallbackChain(primary).slice(1), verdicts, RANKED, ALLOWED_MODEL_IDS, home);
+  return walk(primary, fallbackChain(primary).slice(1), verdicts, RANKED, ALLOWED_MODEL_IDS, primary);
```

## Red

```
 ❯ src/assistant/runtime/run.model-check.test.ts (9 tests | 1 failed | 8 skipped) 17ms
   ❯ runAssistant — the model check (9)
     × moves a pick off the default's line onto the chat default's line, not its own 16ms
 Test Files  1 failed (1)
      Tests  1 failed | 8 skipped (9)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/assistant/runtime/run.model-check.test.ts > runAssistant — the model check > moves a pick off the default's line onto the chat default's line, not its own
AssertionError: expected [ …(2) ] to strictly equal [ …(2) ]
- Expected
+ Received
-     "global.anthropic.claude-sonnet-5-5",
+     "global.anthropic.claude-opus-5",
 ❯ src/assistant/runtime/run.model-check.test.ts:92:31
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/assistant/runtime/run.model-check.test.ts > runAssistant — the model check > moves a pick off the default's line onto the chat default's line, not its own 11ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

```
 ✓ src/assistant/runtime/run.model-check.test.ts > runAssistant — the model check > moves a pick off the default's line onto the chat default's line, not its own 11ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

```
 ✓ src/assistant/runtime/run.model-check.test.ts > runAssistant — the model check > moves a pick off the default's line onto the chat default's line, not its own 12ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

## Reasons

- **tests_item**: the test pins one of 7.624.00 (S2b: the chat and the assistant's runs read the model check)'s rules, the one the break above breaks (a pick that stopped passing falls onto its own model line, not the chat default's line).
- **real_path**: it drives the product's own code (model-fallback.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Refitted** by voc-eval2/1 at 956c28fc7da744168f48f4d877bf66b90526081d: the Break above is the earlier one's rule on the code as 7.625.00's S3 left it (the same rule (a failing pick moves onto its surface default's line, not its own), on checkedChain's home, which S3 made a parameter defaulting to the chat's); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree 8e1f81c1 at 956c28fc7da744168f48f4d877bf66b90526081d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
