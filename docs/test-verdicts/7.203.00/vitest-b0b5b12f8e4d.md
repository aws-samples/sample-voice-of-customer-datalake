---
item: 7.203.00
test: voc-datalake/lib/stacks/api-generator-source-read.test.ts::the document generator's read of the product sources > starts no key with a wildcard
digest: 1612b927cdf435e6d46d7854278313ae338fd0a960618da0b8ec1636fe5cc2bb
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 3a35cad73
tree: 6d50bd377617f86a683cd066d7f8637b37b34377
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
   → expected [ Array(1) ] to strictly equal []
 FAIL  lib/stacks/api-generator-source-read.test.ts > the document generator's read of the product sources > starts no key with a wildcard
AssertionError: expected [ Array(1) ] to strictly equal []
- Expected
+ Received
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ lib/stacks/api-generator-source-read.test.ts > the document generator's read of the product sources > starts no key with a wildcard 5ms
Test Files  1 passed (1)
Tests  1 passed | 2 skipped (3)
```

```
✓ lib/stacks/api-generator-source-read.test.ts > the document generator's read of the product sources > starts no key with a wildcard 6ms
Test Files  1 passed (1)
Tests  1 passed | 2 skipped (3)
```

```
✓ lib/stacks/api-generator-source-read.test.ts > the document generator's read of the product sources > starts no key with a wildcard 6ms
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
- **Judged again** by voc-eval2/1 on tree 6d50bd37 at 3a35cad73 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
