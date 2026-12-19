---
item: 7.607.00
test: voc-datalake/frontend/src/pages/Agents/useRunModelOffer.test.ts::useRunModelOffer > blocks a start on a pick the harness does not take, or an Other id not enabled where checked (7.607.00)
digest: 0bdb3061bcd4122dd9895f9f66746a28b88150882f3962528dd9ab1af13f03b9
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/useRunModelOffer.test.ts -t '^useRunModelOffer > blocks a start on a pick the harness does not take, or an Other id not enabled where checked \(7\.607\.00\)$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

On Kiro the start is blocked for an Other id that does not name Fable and let through for one that does, inverting the Fable-never-on-Kiro rule. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Agents/useRunModelOffer.ts
+++ b/voc-datalake/frontend/src/pages/Agents/useRunModelOffer.ts
@@ -33,1 +33,1 @@
-  const fableOnKiro = offer.harness === 'kiro' && draft.pick === 'other' && namesFable(draft.other)
+  const fableOnKiro = offer.harness === 'kiro' && draft.pick === 'other' && !namesFable(draft.other)  // voc-eval2 break
```

## Red

```
 ❯ src/pages/Agents/useRunModelOffer.test.ts (4 tests | 1 failed | 3 skipped) 17ms
   ❯ useRunModelOffer (4)
     × blocks a start on a pick the harness does not take, or an Other id not enabled where checked (7.607.00) 14ms
 Test Files  1 failed (1)
      Tests  1 failed | 3 skipped (4)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/pages/Agents/useRunModelOffer.test.ts > useRunModelOffer > blocks a start on a pick the harness does not take, or an Other id not enabled where checked (7.607.00)
AssertionError: expected [ false, true ] to strictly equal [ true, false ]
- Expected
+ Received
-   true,
+   true,
 ❯ src/pages/Agents/useRunModelOffer.test.ts:40:8
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/pages/Agents/useRunModelOffer.test.ts > useRunModelOffer > blocks a start on a pick the harness does not take, or an Other id not enabled where checked (7.607.00) 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/pages/Agents/useRunModelOffer.test.ts > useRunModelOffer > blocks a start on a pick the harness does not take, or an Other id not enabled where checked (7.607.00) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/pages/Agents/useRunModelOffer.test.ts > useRunModelOffer > blocks a start on a pick the harness does not take, or an Other id not enabled where checked (7.607.00) 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan)'s rules, the one the break above breaks (on Kiro the start is blocked for an Other id that does not name Fable and let through for one that does, inverting the Fable-never-on-Kiro rule).
- **real_path**: it drives the product's own code (useRunModelOffer.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: expect([blocksStart({ pick: 'other', other: 'claude-fable-5.2' }, kiro), blocksStart({ pick: 'other', other: 'gpt-5.6-sol' }, kiro)]).toStrictEqual([true, false])
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
