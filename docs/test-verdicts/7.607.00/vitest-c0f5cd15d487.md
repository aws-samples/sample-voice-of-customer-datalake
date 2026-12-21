---
item: 7.607.00
test: voc-datalake/frontend/src/pages/Agents/useRunModelOffer.test.ts::useRunModelOffer > reads nothing while the field is not shown, and is for any harness until it reads
digest: a93b9b86b2c12decc3de441e80e7687f2ca68fd7d8642b69cb20140c7ff780ba
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: 956c28fc7da744168f48f4d877bf66b90526081d
tree: 8e1f81c183e76440024dc8e7201293b674185a81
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/useRunModelOffer.test.ts -t '^useRunModelOffer > reads nothing while the field is not shown, and is for any harness until it reads$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

The Registry listing is read even while the model field is not shown. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Agents/useRunModelOffer.ts
+++ b/voc-datalake/frontend/src/pages/Agents/useRunModelOffer.ts
@@ -49,1 +49,1 @@
-    enabled: configured && active, retry: false, retryOnMount: false, staleTime: OFFER_STALE_MS })
+    enabled: configured, retry: false, retryOnMount: false, staleTime: OFFER_STALE_MS })  // voc-eval2 break
```

## Red

```
 ❯ src/pages/Agents/useRunModelOffer.test.ts (5 tests | 1 failed | 4 skipped) 66ms
   ❯ useRunModelOffer (5)
     × reads nothing while the field is not shown, and is for any harness until it reads 65ms
 Test Files  1 failed (1)
      Tests  1 failed | 4 skipped (5)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/pages/Agents/useRunModelOffer.test.ts > useRunModelOffer > reads nothing while the field is not shown, and is for any harness until it reads
AssertionError: expected "vi.fn()" to not be called at all, but actually been called 1 times
Received:
 ❯ src/pages/Agents/useRunModelOffer.test.ts:73:25
     73|     expect(listing).not.toHaveBeenCalled()
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/pages/Agents/useRunModelOffer.test.ts > useRunModelOffer > reads nothing while the field is not shown, and is for any harness until it reads 63ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/pages/Agents/useRunModelOffer.test.ts > useRunModelOffer > reads nothing while the field is not shown, and is for any harness until it reads 64ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/pages/Agents/useRunModelOffer.test.ts > useRunModelOffer > reads nothing while the field is not shown, and is for any harness until it reads 62ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan)'s rules, the one the break above breaks (the Registry listing is read even while the model field is not shown).
- **real_path**: it drives the product's own code (useRunModelOffer.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: expect(listing).not.toHaveBeenCalled()
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 8e1f81c1 at 956c28fc7da744168f48f4d877bf66b90526081d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
