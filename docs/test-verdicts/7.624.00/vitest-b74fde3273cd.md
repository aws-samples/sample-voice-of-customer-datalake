---
item: 7.624.00
test: voc-datalake/lambda/stream/src/bedrock/model-check-read.test.ts::checkVerdicts > says only the check's own words when only its read fails, and tries it again after the short window
digest: 6d145e8aa8fb28958fb9b600cc9a5ce7ccab4a9ccd6944ff1b001de22d25fd90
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/bedrock/model-check-read.test.ts -t '^checkVerdicts > says only the check'"'"'s own words when only its read fails, and tries it again after the short window$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (d66fc1a34 with S2b and voc-mp-d's parts 1-3 applied, unstaged; the ingestor's handler.py merged, 2d53db92) at d66fc1a34e114f0db112ab4bc4d27409d4fd64fd (tree 25887c96), the gate's own pinned command. The author's tree was not edited.

## Break

A failed read of the check row is also warned as a failed model override lookup. In the scratch tree:

```diff
--- a/voc-datalake/lambda/stream/src/bedrock/model-override.ts
+++ b/voc-datalake/lambda/stream/src/bedrock/model-override.ts
@@ -145,1 +145,1 @@
-    const failed = [result, pinned].find((outcome) => outcome?.status === 'rejected');
+    const failed = [result, pinned, check].find((outcome) => outcome?.status === 'rejected');
```

## Red

```
 ❯ src/bedrock/model-check-read.test.ts (8 tests | 1 failed | 7 skipped) 97ms
   ❯ checkVerdicts (8)
     × says only the check's own words when only its read fails, and tries it again after the short window 96ms
 Test Files  1 failed (1)
      Tests  1 failed | 7 skipped (8)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/bedrock/model-check-read.test.ts > checkVerdicts > says only the check's own words when only its read fails, and tries it again after the short window
AssertionError: expected [ [ [ …(2) ], [ …(2) ], …(2) ], 6 ] to strictly equal [ [ [ …(2) ], [ …(2) ] ], 6 ]
- Expected
+ Received
+       "Model override lookup failed; using default:",
+       Error {
+         "message": "Throttled",
+       },
+     ],
+     [
        "Model check read failed; keeping the verdicts last read:",
+       Error {
+         "message": "Throttled",
+       },
+     ],
+     [
+       "Model override lookup failed; using default:",
 ❯ src/bedrock/model-check-read.test.ts:76:64
     77|         ['Model check read failed; keeping the verdicts last read:', n…
     78|         ['Model check read failed; keeping the verdicts last read:', n…
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/bedrock/model-check-read.test.ts > checkVerdicts > says only the check's own words when only its read fails, and tries it again after the short window 85ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

```
 ✓ src/bedrock/model-check-read.test.ts > checkVerdicts > says only the check's own words when only its read fails, and tries it again after the short window 87ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

```
 ✓ src/bedrock/model-check-read.test.ts > checkVerdicts > says only the check's own words when only its read fails, and tries it again after the short window 85ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

## Reasons

- **tests_item**: the test pins one of 7.624.00 (S2b: the chat and the assistant's runs read the model check)'s rules, the one the break above breaks (a failed read of the check row is also warned as a failed model override lookup).
- **real_path**: it drives the product's own code (model-override.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
