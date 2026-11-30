---
item: 7.203.00
test: voc-datalake/lib/stacks/api-generator-source-read.test.ts::the document generator's read of the product sources > starts no key with a wildcard
digest: 041b9758ae81814e3e6848230149cfd0fbdc0d9886a0aee662e063571f60f1bf
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 2946933c0
tree: 1b5d36b23647daa32219ea40230de68429f572bb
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/api-generator-source-read.test.ts -t '^the document generator'"'"'s read of the product sources > starts no key with a wildcard$'
```

Every run below is this command, from a scratch tree checked out at 2946933c0 (7.202.01, the carry's base) whose `voc-datalake/lib` was made equal to the carried staged tree (`diff -rq` empty). The release's code, this test file and its helpers are byte for byte e8c09dbaf's, its first commit, whose verdict this one carries. The three green runs add `--reporter=verbose`: the same selection, and the passing test's own line is printed only with it when not on a terminal. The scratch tree's `frontend/dist` was built there with `vite build`, which the API stack's synth packages. The file's three tests passed there before the breaks. The author's tree was not edited.

## Break

The read put back as it was in 7.194.00: one pattern with a leading wildcard for every scope's text, in the scratch
tree:

```diff
--- a/voc-datalake/lib/stacks/api-job-lambdas.ts
+++ b/voc-datalake/lib/stacks/api-job-lambdas.ts
@@ -226,5 +226,5 @@
   documentGeneratorRole.addToPrincipalPolicy(new iam.PolicyStatement({
     actions: ['s3:GetObject'],
-    resources: [PRODUCT_SOURCE_TEXT_READ, WORKSPACE_PRODUCT_SOURCE_TEXT_READ, PRODUCT_SOURCE_IMAGE_READ]
+    resources: [`*${PRODUCT_SOURCE_TEXT_READ}`, PRODUCT_SOURCE_IMAGE_READ]
       .map((key) => rawDataBucket.arnForObjects(key)),
   }));
```

## Red

```
     × starts no key with a wildcard 7ms
 FAIL  lib/stacks/api-generator-source-read.test.ts > the document generator's read of the product sources > starts no key with a wildcard
AssertionError: expected [ Array(1) ] to strictly equal []
 ❯ lib/stacks/api-generator-source-read.test.ts:46:59
      Tests  1 failed | 2 skipped (3)
```

## Green

After `api-job-lambdas.ts` was copied back and compared byte-identical to the staged file:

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

```
 ✓ lib/stacks/api-generator-source-read.test.ts > the document generator's read of the product sources > starts no key with a wildcard 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **Tests the item.** No key of the generator's product-source read starts with `*` or `?`. That is the release's
  rule, a grant held to its own key shapes rather than to the bucket's layout. A guard that it reads some key at all
  stops an empty list from passing.
- **Real path.** The synthesized API stack's template, read through the suite's `roleStatements` helper.
- **Not a tautology.** The pattern and the expected empty list are the test's literals.
- **Fails on the break.** The 7.194.00 grant (the one my note on that release named) is red at line 46, the test's
  assertion, naming the leading-wildcard key.
- **Stable.** Green 3/3 after the restore. A deterministic synth: no clock, no network, no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark. It is in the CDK suite
  (`lib/`).
- **Carried.** First judged at e8c09dbaf as 7.204.00 (voc-eval2/1); carried as 7.203.00 onto 7.202.01 with the code, the test and its helpers unchanged. The Break, Red and Green above are this carry's run.
