---
item: 7.203.00
test: voc-datalake/lib/stacks/api-generator-source-read.test.ts::the document generator's read of the product sources > names exactly the deployment's and a workspace's extracted text and the deployment's raw/, in one statement
digest: 16027d95fb0797f6fd8f8f07406e5ff09167811338175cbd73555c248427ccb5
verdict: ACCEPT
evaluator: voc-eval/118
author: voc-mp-b/author
sha: 67dc27ecc
tree: eb0ffb2b045b3ed4891a68c4570a27e8539418ef
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The document generator's GetObject on the product sources names each scope's key shape. Before, it was one pattern
with a leading wildcard, `*projects/*/product_docs/extracted/*`. Now its one statement names:
- the deployment's `projects/*/product_docs/extracted/*`;
- a workspace's `ws/ws_<26 ?>/projects/*/product_docs/extracted/*`;
- the deployment's `projects/*/product_docs/raw/*`, for an image.

The role's duplicate `kms:Decrypt`, the shared memory recall's own on the key its table grants already decrypt with,
is left out to keep its inline policy under 70%. What the extract reads is unchanged.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/api-generator-source-read.test.ts -t '^the document generator'"'"'s read of the product sources > names exactly the deployment'"'"'s and a workspace'"'"'s extracted text and the deployment'"'"'s raw\/, in one statement$'
```

Every run below is this command, from a scratch tree checked out at 2946933c0 (7.202.01, the carry's base) whose `voc-datalake/lib` was made equal to the carried staged tree (`diff -rq` empty). The release's code, this test file and its helpers are byte for byte e8c09dbaf's, its first commit, whose verdict this one carries. The three green runs add `--reporter=verbose`: the same selection, and the passing test's own line is printed only with it when not on a terminal. The scratch tree's `frontend/dist` was built there with `vite build`, which the API stack's synth packages. The file's three tests passed there before the breaks. The author's tree was not edited.

## Break

The workspace's text read dropped from the generator's statement (the deployment's text and image reads kept), in the
scratch tree:

```diff
diff --git a/voc-datalake/lib/stacks/api-job-lambdas.ts b/voc-datalake/lib/stacks/api-job-lambdas.ts
--- a/voc-datalake/lib/stacks/api-job-lambdas.ts
+++ b/voc-datalake/lib/stacks/api-job-lambdas.ts
@@ -225,7 +225,7 @@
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

```
     × names exactly the deployment's and a workspace's extracted text and the deployment's raw/, in one statement 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/api-generator-source-read.test.ts > the document generator's read of the product sources > names exactly the deployment's and a workspace's extracted text and the deployment's raw/, in one statement
AssertionError: expected [ …(2) ] to strictly equal [ …(3) ]
- Expected
+ Received
-   "ws/ws_??????????????????????????/projects/*/product_docs/extracted/*",
 ❯ lib/stacks/api-generator-source-read.test.ts:36:46
```

## Green

After the file was copied back and compared byte-identical:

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
✓ lib/stacks/api-generator-source-read.test.ts > the document generator's read of the product sources > names exactly the deployment's and a workspace's extracted text and the deployment's raw/, in one statement 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **Tests the item.** The role's product-source statements are one `s3:GetObject` statement naming exactly the
  deployment's text, a workspace's text (one id segment) and the deployment's raw/. Nothing broader sits beside them,
  and none is missing.
- **Real path.** The synthesized API stack's template, read through the suite's `roleStatements` helper. The key
  shape matches the code's: `scoped_object_key` writes `ws/{ws id}/projects/{id}/product_docs/extracted/{doc}.txt`,
  and the bucket's other workspace grants use the same pattern.
- **Not a tautology.** The expected keys are the test's literals, not the stack's exported constants.
- **Fails on the break.** With the workspace's read dropped, the key list misses it. That is red at line 36, the
  test's assertion; a workspace's extract would be denied its sources' text.
- **Stable.** Green 3/3 after the restore. A deterministic synth: no clock, no network, no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark. It is in the CDK suite
  (`lib/`).
- **Carried.** First judged at e8c09dbaf as 7.204.00 (voc-eval2/1); carried as 7.203.00 onto 7.202.01 with the code, the test and its helpers unchanged. The Break, Red and Green above are this carry's run.
- **Judged again** by voc-eval/118 on voc-lead's carry of voc-mp-e's 2c58e9248 as 7.215.00 (tree eb0ffb2b, at 67dc27ecc): the suite's vitest.config.ts now starts its workers with --disable-wasm-trap-handler, which moved the digest; the test is unchanged. The same break; the Break, Red and Green above are this run's.
