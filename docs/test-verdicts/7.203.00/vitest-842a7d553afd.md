---
item: 7.203.00
test: voc-datalake/lib/stacks/api-generator-source-read.test.ts::the document generator's read of the product sources > names exactly the deployment's and a workspace's extracted text and the deployment's raw/, in one statement
digest: 9dddff760e9265c83385c6cfd6e319c992d08e23d490caa65e6d33a1440f8380
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-b/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/api-generator-source-read.test.ts -t '^the document generator'"'"'s read of the product sources > names exactly the deployment'"'"'s and a workspace'"'"'s extracted text and the deployment'"'"'s raw\/, in one statement$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

## Break

The workspace's text read dropped from the generator's statement (the deployment's text and image reads kept), in the scratch tree

```diff
diff --git a/voc-datalake/lib/stacks/api-job-lambdas.ts b/voc-datalake/lib/stacks/api-job-lambdas.ts
--- a/voc-datalake/lib/stacks/api-job-lambdas.ts
+++ b/voc-datalake/lib/stacks/api-job-lambdas.ts
@@ -226,7 +226,7 @@
   // (WORKSPACE_PRODUCT_SOURCE_TEXT_READ: the extract runs in its job's workspace; no image there yet).
   documentGeneratorRole.addToPrincipalPolicy(new iam.PolicyStatement({
     actions: ['s3:GetObject'],
-    resources: [PRODUCT_SOURCE_TEXT_READ, WORKSPACE_PRODUCT_SOURCE_TEXT_READ, PRODUCT_SOURCE_IMAGE_READ]
+    resources: [PRODUCT_SOURCE_TEXT_READ, PRODUCT_SOURCE_IMAGE_READ]
       .map((key) => rawDataBucket.arnForObjects(key)),
   }));
   // Prototype HTML: write new prototypes + read prior ones (feedback-driven
```

## Red

The recorded break replayed on this tree:

```
 × lib/stacks/api-generator-source-read.test.ts > the document generator's read of the product sources > names exactly the deployment's and a workspace's extracted text and the deployment's raw/, in one statement 10ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
 FAIL  lib/stacks/api-generator-source-read.test.ts > the document generator's read of the product sources > names exactly the deployment's and a workspace's extracted text and the deployment's raw/, in one statement
AssertionError: expected [ …(2) ] to strictly equal [ …(3) ]
- Expected
+ Received
```

## Green

Three runs after restoring (byte-equal), one at a time.

```
 ✓ lib/stacks/api-generator-source-read.test.ts > the document generator's read of the product sources > names exactly the deployment's and a workspace's extracted text and the deployment's raw/, in one statement 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ lib/stacks/api-generator-source-read.test.ts > the document generator's read of the product sources > names exactly the deployment's and a workspace's extracted text and the deployment's raw/, in one statement 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ lib/stacks/api-generator-source-read.test.ts > the document generator's read of the product sources > names exactly the deployment's and a workspace's extracted text and the deployment's raw/, in one statement 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **Tests the item.** Names exactly the deployment's and a workspace's extracted text and the deployment's raw/, in one statement.
- **Real path.** The synthesized API stack's template, read through the suite's `roleStatements` helper. The key
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the workspace's text read dropped from the generator's statement (the deployment's text and image reads kept), in the scratch tree), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval2/1 on tree 6d50bd37 at 3a35cad73 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 11's frozen 1454d1a9e (its carries edited this test's file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change and the landing fix (shared/workspace_deletes.py) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4, voc-lead's carry log): not carried by m3-2-freeze; replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
