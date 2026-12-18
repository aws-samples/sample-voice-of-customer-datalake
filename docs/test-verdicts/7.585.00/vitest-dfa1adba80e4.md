---
item: 7.585.00
test: voc-datalake/lib/stacks/core-stack.test.ts::VocCoreStack synth context > merges IAM statements the way a real deploy's feature flags do
digest: 09dbc27d398e221a25789ac6515c0141852539914a9357fa9ca0c661ae968b5a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: ab80989d4d0395ad4675c7ef541dc4a7164ec3b7
tree: 739adfa8932896736a58025e101c269a2d8b668b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's slice C2 (docs/multi-workspace.md, the cut-over's precondition (e4), question 10): after the close, an S3 object outside ws/ is refused and kept.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/core-stack.test.ts -t '^VocCoreStack synth context > merges IAM statements the way a real deploy'"'"'s feature flags do$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

The product-doc extractor's role loses the migration freeze row's GetItem statement. In the scratch tree:

```diff
--- a/voc-datalake/lib/stacks/core-product-doc-extractor.ts
+++ b/voc-datalake/lib/stacks/core-product-doc-extractor.ts
@@ -91,1 +91,1 @@
-  grantMigrationFreezeRead(role, workspacesTable);
+  // grantMigrationFreezeRead dropped // voc-eval2 break
```

## Red

```
 ❯ lib/stacks/core-stack.test.ts (57 tests | 1 failed | 56 skipped) 634ms
   ❯ VocCoreStack synth context (2)
     × merges IAM statements the way a real deploy's feature flags do 632ms
 Test Files  1 failed (1)
      Tests  1 failed | 56 skipped (57)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/core-stack.test.ts > VocCoreStack synth context > merges IAM statements the way a real deploy's feature flags do
AssertionError: the doc-extractor role's statement count moved: either the synth context lost @aws-cdk/aws-iam:minimizePolicies, or this policy gained a statement. Both want reading.: expected 13 to be 14 // Object.is equality
- Expected
+ Received
- 14
+ 13
 ❯ lib/stacks/core-stack.test.ts:173:7
    173|     ).toBe(14);
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/core-stack.test.ts > VocCoreStack synth context > merges IAM statements the way a real deploy's feature flags do 635ms
 Test Files  1 passed (1)
      Tests  1 passed | 56 skipped (57)
```

```
 ✓ lib/stacks/core-stack.test.ts > VocCoreStack synth context > merges IAM statements the way a real deploy's feature flags do 641ms
 Test Files  1 passed (1)
      Tests  1 passed | 56 skipped (57)
```

```
 ✓ lib/stacks/core-stack.test.ts > VocCoreStack synth context > merges IAM statements the way a real deploy's feature flags do 668ms
 Test Files  1 passed (1)
      Tests  1 passed | 56 skipped (57)
```

## Reasons

- **tests_item**: the test pins one of slice C2's rules, the one the break above breaks (the product-doc extractor's role loses the migration freeze row's GetItem statement.).
- **real_path**: it drives the product's own code (core-product-doc-extractor.ts) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `expect(statementCount(...'ProductDocExtractorLambdaServiceRoleDefaultPolicy'...)).toBe(14)` fails with 13.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 739adfa8 at ab80989d4d0395ad4675c7ef541dc4a7164ec3b7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
