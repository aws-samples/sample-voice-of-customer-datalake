---
item: 7.627.00
test: voc-datalake/frontend/src/pages/ProjectDetail/DocumentsTab.prototypeActions.test.tsx::a prototype's actions bar in the Documents tab > gives a viewer the two links alone, and no Review menu
digest: e8b20694563d04b997bf5fbe641f5471017a8ffdc11390b2932050465e949ace
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 30e8fe5f733fa6d349793a5936af605babfc3928
tree: fd23de09fae26c5de7f37d2dd441d35c627b713e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's items: a persona's avatar retries and says when it could not be made, and the document editor opens as the page alone; and 7.626.00's app store gaps closed.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/ProjectDetail/DocumentsTab.prototypeActions.test.tsx -t '^a prototype'"'"'s actions bar in the Documents tab > gives a viewer the two links alone, and no Review menu$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (30e8fe5f7 with 7.627.00's first and second parts applied, unstaged: voc-mp-d's items 1 to 4 and the avatars, and voc-mp-g's items 2, 7, 6, 3a and 3b and the canvas spec's fix) at 30e8fe5f733fa6d349793a5936af605babfc3928 (tree fd23de09), the gate's own pinned command. The author's tree was not edited.

## Break

A viewer of a CDN prototype is given the editor's review actions (assistant, feedback, revise) and so a Review menu. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/ProjectDetail/DocumentPrototypeView.tsx
+++ b/voc-datalake/frontend/src/pages/ProjectDetail/DocumentPrototypeView.tsx
@@ -221,1 +221,1 @@
-  const review: PrototypeAction[] = canEdit ? [
+  const review: PrototypeAction[] = canEdit || url !== undefined ? [
```

## Red

```
 ❯ src/pages/ProjectDetail/DocumentsTab.prototypeActions.test.tsx (3 tests | 1 failed | 2 skipped) 497ms
   ❯ a prototype's actions bar in the Documents tab (3)
     × gives a viewer the two links alone, and no Review menu 495ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/pages/ProjectDetail/DocumentsTab.prototypeActions.test.tsx > a prototype's actions bar in the Documents tab > gives a viewer the two links alone, and no Review menu
AssertionError: expected [ [ …(3) ], …(1) ] to strictly equal [ [], [ 'Open in new tab', …(1) ] ]
- Expected
+ Received
-   [],
+   [
+     "Edit with the assistant",
+     "Feedback",
+     "Revise with feedback",
+   ],
 ❯ src/pages/ProjectDetail/DocumentsTab.prototypeActions.test.tsx:64:8
     65|     expect(screen.queryByRole('button', { name: 'Review' })).not.toBeI…
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/pages/ProjectDetail/DocumentsTab.prototypeActions.test.tsx > a prototype's actions bar in the Documents tab > gives a viewer the two links alone, and no Review menu 408ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/pages/ProjectDetail/DocumentsTab.prototypeActions.test.tsx > a prototype's actions bar in the Documents tab > gives a viewer the two links alone, and no Review menu 455ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/pages/ProjectDetail/DocumentsTab.prototypeActions.test.tsx > a prototype's actions bar in the Documents tab > gives a viewer the two links alone, and no Review menu 274ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **tests_item**: the test pins one of 7.627.00 (the owner's items 7, 6, 3a and 3b: the card row, every section's New, the prototype's designed length and its actions bar)'s rules, the one the break above breaks (a viewer of a CDN prototype is given the editor's review actions (assistant, feedback, revise) and so a Review menu).
- **real_path**: it drives the product's own code (DocumentPrototypeView.tsx) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
