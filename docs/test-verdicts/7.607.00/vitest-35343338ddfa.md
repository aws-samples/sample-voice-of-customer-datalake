---
item: 7.607.00
test: voc-datalake/frontend/src/pages/Agents/RunNowConfirm.test.tsx::RunNowConfirm: the model for this run (7.58.00) > offers every choice, as before, where the Registry does not answer (7.607.00)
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/RunNowConfirm.test.tsx -t '^RunNowConfirm: the model for this run \(7\.58\.00\) > offers every choice, as before, where the Registry does not answer \(7\.607\.00\)$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

When the Registry refuses the read, the field assumes the native harness instead of any, so the Kiro-only GPT 5.6 choices disappear. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Agents/useRunModelOffer.ts
+++ b/voc-datalake/frontend/src/pages/Agents/useRunModelOffer.ts
@@ -48,1 +48,1 @@
-  if (read.data === undefined) return { harness: 'any', enabled: null, check: null, refused: {}, retentionMode: 'unknown' }
+  if (read.data === undefined) return { harness: read.isError ? 'native' : 'any', enabled: null, check: null, refused: {}, retentionMode: 'unknown' }  // voc-eval2 refit
```

## Red

```
 ❯ src/pages/Agents/RunNowConfirm.test.tsx (22 tests | 1 failed | 21 skipped) 189ms
   ❯ RunNowConfirm: the model for this run (7.58.00) (20)
     × offers every choice, as before, where the Registry does not answer (7.607.00) 187ms
 Test Files  1 failed (1)
      Tests  1 failed | 21 skipped (22)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > offers every choice, as before, where the Registry does not answer (7.607.00)
AssertionError: expected [ 'Each role\'s own model', …(5) ] to include 'GPT 5.6 Sol (Kiro only)'
 ❯ src/pages/Agents/RunNowConfirm.test.tsx:189:29
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > offers every choice, as before, where the Registry does not answer (7.607.00) 177ms
 Test Files  1 passed (1)
      Tests  1 passed | 21 skipped (22)
```

```
 ✓ src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > offers every choice, as before, where the Registry does not answer (7.607.00) 182ms
 Test Files  1 passed (1)
      Tests  1 passed | 21 skipped (22)
```

```
 ✓ src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > offers every choice, as before, where the Registry does not answer (7.607.00) 183ms
 Test Files  1 passed (1)
      Tests  1 passed | 21 skipped (22)
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan)'s rules, the one the break above breaks (when the Registry refuses the read, the field assumes the native harness instead of any, so the Kiro-only GPT 5.6 choices disappear).
- **real_path**: it drives the product's own code (useRunModelOffer.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: expect(await options()).toContain('GPT 5.6 Sol (Kiro only)')
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Refitted** by voc-eval2/1 at e25cf6149: the Break above is the earlier one's rule on the code as 7.616.00 left it (an unread Registry taken as native, on the line as it reads now (it gained `refused` and `retentionMode`)); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
