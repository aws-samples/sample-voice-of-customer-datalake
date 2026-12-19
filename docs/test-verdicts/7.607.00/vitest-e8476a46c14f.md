---
item: 7.607.00
test: voc-datalake/frontend/src/pages/Agents/RunNowConfirm.test.tsx::RunNowConfirm: the model for this run (7.58.00) > makes Other model… the enabled-models list where the roles run on both harnesses too (7.607.00)
digest: 4de8876040044f5f8beef76a0f4907e0d0b291804d31e1cf496ce327ab516144
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering model plan (the owner's item of 2026-12-14; train 61, voc-lead's 13:51 and 14:11).

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/RunNowConfirm.test.tsx -t '^RunNowConfirm: the model for this run \(7\.58\.00\) > makes Other model… the enabled-models list where the roles run on both harnesses too \(7\.607\.00\)$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

On a run whose roles are on both harnesses Other model… becomes a typed Model ID field instead of the enabled-models list. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Agents/ModelChoiceField.tsx
+++ b/voc-datalake/frontend/src/pages/Agents/ModelChoiceField.tsx
@@ -101,1 +101,1 @@
-  if (harness === 'native' || harness === 'mixed') {
+  if (harness === 'native') {  // voc-eval2 break
```

## Red

```
 ❯ src/pages/Agents/RunNowConfirm.test.tsx (22 tests | 1 failed | 21 skipped) 200ms
   ❯ RunNowConfirm: the model for this run (7.58.00) (20)
     × makes Other model… the enabled-models list where the roles run on both harnesses too (7.607.00) 196ms
 Test Files  1 failed (1)
      Tests  1 failed | 21 skipped (22)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > makes Other model… the enabled-models list where the roles run on both harnesses too (7.607.00)
Error: expect(element).not.toBeInTheDocument()
expected document not to contain element, found <input
 ❯ src/pages/Agents/RunNowConfirm.test.tsx:211:53
    211|     expect(screen.queryByLabelText('Model ID')).not.toBeInTheDocument()
    212|     expect(screen.getByLabelText('Enabled model')).toBeInTheDocument()
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > makes Other model… the enabled-models list where the roles run on both harnesses too (7.607.00) 178ms
 Test Files  1 passed (1)
      Tests  1 passed | 21 skipped (22)
```

```
 ✓ src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > makes Other model… the enabled-models list where the roles run on both harnesses too (7.607.00) 192ms
 Test Files  1 passed (1)
      Tests  1 passed | 21 skipped (22)
```

```
 ✓ src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > makes Other model… the enabled-models list where the roles run on both harnesses too (7.607.00) 177ms
 Test Files  1 passed (1)
      Tests  1 passed | 21 skipped (22)
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan)'s rules, the one the break above breaks (on a run whose roles are on both harnesses Other model… becomes a typed Model ID field instead of the enabled-models list).
- **real_path**: it drives the product's own code (ModelChoiceField.tsx) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: expect(screen.queryByLabelText('Model ID')).not.toBeInTheDocument()
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
