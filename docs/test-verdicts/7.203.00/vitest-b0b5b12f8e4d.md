---
item: 7.203.00
test: voc-datalake/lib/stacks/api-generator-source-read.test.ts::the document generator's read of the product sources > starts no key with a wildcard
digest: 64eca777023204868b2cc09ab6502577488e847edf2469e9ae18d56af84ec899
verdict: ACCEPT
evaluator: voc-eval/228
author: voc-mp-b/author
sha: 1af767042
tree: 2b36955e7a57b90a4eca4fec87a497811e3b4539
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The document generator's read of the product sources names each scope's key shape: no leading wildcard.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/api-generator-source-read.test.ts -t '^the document generator'"'"'s read of the product sources > starts no key with a wildcard$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's tree (the `tree` above); re-recorded at 1af767042 on the five's landing tree (2b36955e): its file or a fixture it reads changed. The author's tree was not edited.

## Break

The read put back as it was in 7.194.00: one pattern with a leading wildcard for every scope's text, in the scratch tree

```diff
diff --git a/voc-datalake/lib/stacks/api-job-lambdas.ts b/voc-datalake/lib/stacks/api-job-lambdas.ts
--- a/voc-datalake/lib/stacks/api-job-lambdas.ts
+++ b/voc-datalake/lib/stacks/api-job-lambdas.ts
@@ -226,7 +226,7 @@
   // (WORKSPACE_PRODUCT_SOURCE_TEXT_READ: the extract runs in its job's workspace; no image there yet).
   documentGeneratorRole.addToPrincipalPolicy(new iam.PolicyStatement({
     actions: ['s3:GetObject'],
-    resources: [PRODUCT_SOURCE_TEXT_READ, WORKSPACE_PRODUCT_SOURCE_TEXT_READ, PRODUCT_SOURCE_IMAGE_READ]
+    resources: [`*${PRODUCT_SOURCE_TEXT_READ}`, PRODUCT_SOURCE_IMAGE_READ]
       .map((key) => rawDataBucket.arnForObjects(key)),
   }));
   // Prototype HTML: write new prototypes + read prior ones (feedback-driven
```

## Red

```
     × starts no key with a wildcard 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/api-generator-source-read.test.ts > the document generator's read of the product sources > starts no key with a wildcard
AssertionError: expected [ Array(1) ] to strictly equal []
- Expected
+ Received
- []
+ [
+   "*projects/*/product_docs/extracted/*",
+ ]
 ❯ lib/stacks/api-generator-source-read.test.ts:46:59
```

The failure is the test's own expectation, shown above.

## Green

After `api-job-lambdas.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ lib/stacks/api-generator-source-read.test.ts > the document generator's read of the product sources > starts no key with a wildcard 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ lib/stacks/api-generator-source-read.test.ts > the document generator's read of the product sources > starts no key with a wildcard 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ lib/stacks/api-generator-source-read.test.ts > the document generator's read of the product sources > starts no key with a wildcard 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **Tests the item.** Starts no key with a wildcard.
- **Real path.** The synthesized API stack's template, read through the suite's `roleStatements` helper.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the read put back as it was in 7.194.00: one pattern with a leading wildcard for every scope's text, in the scratch tree), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
