---
item: 7.616.00
test: voc-datalake/frontend/src/pages/Settings/KiroKeyCard.test.tsx::the Kiro CLI card > reads the Registry again once a listing ends, so each role's Kiro line shows the new pick
digest: aa24972e7516b217391a0ee035d36f473621f7a3303bc886e6ba00d8f68f39cd
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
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

A deployment administrator can run the six judgement seats on Fable 5.2, off by default and only where the account's retention allows it; native Fable's follow-ups: the run and start dialogs grey Fab…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Settings/KiroKeyCard.test.tsx -t '^the Kiro CLI card > reads the Registry again once a listing ends, so each role'"'"'s Kiro line shows the new pick$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (e25cf6149 with 7.616.00 applied, unstaged) at e25cf614918ad899bc071cee3ad20432c762d71a (tree c3c8540f), the gate's own pinned command. The author's tree was not edited.

## Break

The Registry is not read again when a listing ends. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Settings/KiroKeyCard.tsx
+++ b/voc-datalake/frontend/src/pages/Settings/KiroKeyCard.tsx
@@ -117,1 +117,1 @@
-    if (wasUnderWay.current && !underWay) void queryClient.invalidateQueries({ queryKey: engineeringRegistryKeys.all() })
+    if (false) void queryClient.invalidateQueries({ queryKey: engineeringRegistryKeys.all() })
```

## Red

```
 ❯ src/pages/Settings/KiroKeyCard.test.tsx (11 tests | 1 failed | 10 skipped) 87ms
   ❯ the Kiro CLI card (11)
     × reads the Registry again once a listing ends, so each role's Kiro line shows the new pick 85ms
 Test Files  1 failed (1)
      Tests  1 failed | 10 skipped (11)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/pages/Settings/KiroKeyCard.test.tsx > the Kiro CLI card > reads the Registry again once a listing ends, so each role's Kiro line shows the new pick
AssertionError: expected [ +0, [] ] to strictly equal [ +0, [ [ 'engineering-registry' ] ] ]
- Expected
+ Received
-   [
-     [
-       "engineering-registry",
-     ],
-   ],
+   [],
 ❯ src/pages/Settings/KiroKeyCard.test.tsx:177:100
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/pages/Settings/KiroKeyCard.test.tsx > the Kiro CLI card > reads the Registry again once a listing ends, so each role's Kiro line shows the new pick 91ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

```
 ✓ src/pages/Settings/KiroKeyCard.test.tsx > the Kiro CLI card > reads the Registry again once a listing ends, so each role's Kiro line shows the new pick 88ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

```
 ✓ src/pages/Settings/KiroKeyCard.test.tsx > the Kiro CLI card > reads the Registry again once a listing ends, so each role's Kiro line shows the new pick 87ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

## Reasons

- **tests_item**: the test pins one of 7.616.00 (Fable for the judgement seats; a workspace's every counter swept at its delete)'s rules, the one the break above breaks (the Registry is not read again when a listing ends).
- **real_path**: it drives the product's own code (KiroKeyCard.tsx) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
