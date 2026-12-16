---
item: 7.607.00
test: voc-datalake/frontend/src/pages/Agents/RunNowConfirm.test.tsx::RunNowConfirm: the model for this run (7.58.00) > refuses a GPT 5.6 pick made before the listing said every role runs natively, and starts nothing (7.607.00)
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/RunNowConfirm.test.tsx -t '^RunNowConfirm: the model for this run \(7\.58\.00\) > refuses a GPT 5\.6 pick made before the listing said every role runs natively, and starts nothing \(7\.607\.00\)$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

The dialog's start check ignores the harness the listing read, so a GPT 5.6 pick the native roles refuse is still said to be refused but no longer holds the Start run button. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Agents/RunNowConfirm.tsx
+++ b/voc-datalake/frontend/src/pages/Agents/RunNowConfirm.tsx
@@ -81,1 +81,1 @@
-  const blocked = engineering && (issue === undefined || (feature && issue === null) || blocksStart(model, offer))
+  const blocked = engineering && (issue === undefined || (feature && issue === null) || blocksStart(model, { ...offer, harness: 'any' }))  // voc-eval2 break
```

## Red

```
 ❯ src/pages/Agents/RunNowConfirm.test.tsx (14 tests | 1 failed | 13 skipped) 143ms
   ❯ RunNowConfirm: the model for this run (7.58.00) (12)
     × refuses a GPT 5.6 pick made before the listing said every role runs natively, and starts nothing (7.607.00) 141ms
 Test Files  1 failed (1)
      Tests  1 failed | 13 skipped (14)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > refuses a GPT 5.6 pick made before the listing said every role runs natively, and starts nothing (7.607.00)
Error: expect(element).toBeDisabled()
Received element is not disabled:
 ❯ src/pages/Agents/RunNowConfirm.test.tsx:114:63
    112|     expect(await screen.findByRole('alert')).toHaveTextContent(
    114|     expect(screen.getByRole('button', { name: 'Start run' })).toBeDisa…
    115|     expect(onConfirm).not.toHaveBeenCalled()
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > refuses a GPT 5.6 pick made before the listing said every role runs natively, and starts nothing (7.607.00) 137ms
 Test Files  1 passed (1)
      Tests  1 passed | 13 skipped (14)
```

```
 ✓ src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > refuses a GPT 5.6 pick made before the listing said every role runs natively, and starts nothing (7.607.00) 143ms
 Test Files  1 passed (1)
      Tests  1 passed | 13 skipped (14)
```

```
 ✓ src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > refuses a GPT 5.6 pick made before the listing said every role runs natively, and starts nothing (7.607.00) 139ms
 Test Files  1 passed (1)
      Tests  1 passed | 13 skipped (14)
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan)'s rules, the one the break above breaks (the dialog's start check ignores the harness the listing read, so a GPT 5.6 pick the native roles refuse is still said to be refused but no longer holds the Start run button).
- **real_path**: it drives the product's own code (RunNowConfirm.tsx) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: expect(screen.getByRole('button', { name: 'Start run' })).toBeDisabled()
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 434fb577 at 5115aaa68 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
