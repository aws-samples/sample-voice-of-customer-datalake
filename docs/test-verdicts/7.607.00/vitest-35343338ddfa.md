---
item: 7.607.00
test: voc-datalake/frontend/src/pages/Agents/RunNowConfirm.test.tsx::RunNowConfirm: the model for this run (7.58.00) > offers every choice, as before, where the Registry does not answer (7.607.00)
digest: 0c8a0605ba5a32b601197575186d3739f35d39b248dd2f735e5e4aafb47a083b
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: 5115aaa68
tree: 434fb577fee33b55284e33da1327ae269c78df43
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
@@ -42,1 +42,1 @@
-  if (read.data === undefined) return { harness: 'any', enabled: null, check: null }
+  if (read.data === undefined) return { harness: read.isError ? 'native' : 'any', enabled: null, check: null }  // voc-eval2 break
```

## Red

```
 ❯ src/pages/Agents/RunNowConfirm.test.tsx (14 tests | 1 failed | 13 skipped) 158ms
   ❯ RunNowConfirm: the model for this run (7.58.00) (12)
     × offers every choice, as before, where the Registry does not answer (7.607.00) 157ms
 Test Files  1 failed (1)
      Tests  1 failed | 13 skipped (14)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > offers every choice, as before, where the Registry does not answer (7.607.00)
AssertionError: expected [ 'Each role\'s own model', …(5) ] to include 'GPT 5.6 Sol (Kiro only)'
 ❯ src/pages/Agents/RunNowConfirm.test.tsx:129:29
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > offers every choice, as before, where the Registry does not answer (7.607.00) 150ms
 Test Files  1 passed (1)
      Tests  1 passed | 13 skipped (14)
```

```
 ✓ src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > offers every choice, as before, where the Registry does not answer (7.607.00) 151ms
 Test Files  1 passed (1)
      Tests  1 passed | 13 skipped (14)
```

```
 ✓ src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > offers every choice, as before, where the Registry does not answer (7.607.00) 154ms
 Test Files  1 passed (1)
      Tests  1 passed | 13 skipped (14)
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
- **Judged again** by voc-eval2/1 on tree 434fb577 at 5115aaa68 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
