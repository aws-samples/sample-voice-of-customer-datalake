---
item: 7.585.00
test: voc-datalake/lib/stacks/core-stack.test.ts::VocCoreStack synth context > merges IAM statements the way a real deploy's feature flags do
digest: 1e22019107b33ca181f4affe9c75e40ae26addd5927a1dcda572d1f887d2709e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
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
@@ -1,1 +1,1 @@
-  grantMigrationFreezeRead(role, workspacesTable);
+  // grantMigrationFreezeRead dropped // voc-eval2 break
```

## Red

```
   → the doc-extractor role's statement count moved: either the synth context lost @aws-cdk/aws-iam:minimizePolicies, or this policy gained a statement. Both want reading.: expected 13 to be 14 // Object.is equality
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/core-stack.test.ts > VocCoreStack synth context > merges IAM statements the way a real deploy's feature flags do
AssertionError: the doc-extractor role's statement count moved: either the synth context lost @aws-cdk/aws-iam:minimizePolicies, or this policy gained a statement. Both want reading.: expected 13 to be 14 // Object.is equality
- Expected
+ Received
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ lib/stacks/core-stack.test.ts > VocCoreStack synth context > merges IAM statements the way a real deploy's feature flags do 628ms
Test Files  1 passed (1)
Tests  1 passed | 56 skipped (57)
```

```
✓ lib/stacks/core-stack.test.ts > VocCoreStack synth context > merges IAM statements the way a real deploy's feature flags do 633ms
Test Files  1 passed (1)
Tests  1 passed | 56 skipped (57)
```

```
✓ lib/stacks/core-stack.test.ts > VocCoreStack synth context > merges IAM statements the way a real deploy's feature flags do 632ms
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
