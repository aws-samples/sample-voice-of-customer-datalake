---
item: 7.627.00
test: voc-datalake/frontend/e2e/tests/document-canvas.spec.ts::document canvas > first open: the document alone at the full width, no side section (7.627.00)
digest: dc9356038e3e6bba0ccaa381215b4fd6db158a636a1119b66cc305a2669b1652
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
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/document-canvas.spec.ts -g '(^| )document canvas first open: the document alone at the full width, no side section \(7\.627\.00\)$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (30e8fe5f7 with 7.627.00's first parts applied, unstaged: voc-mp-d's items 1 to 4 and the avatars' parts A and B, and voc-mp-g's item 2) at 30e8fe5f733fa6d349793a5936af605babfc3928 (tree fd23de09), the gate's own pinned command. The author's tree was not edited.

## Break

Without a stored choice the document page opens with Contents shown, as before 7.627.00, not the document alone. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/components/DocumentCanvas/page/usePageView.ts
+++ b/voc-datalake/frontend/src/components/DocumentCanvas/page/usePageView.ts
@@ -40,1 +40,1 @@
-const VIEW_DEFAULTS: StoredView = { comments: false, outline: false, fullWidth: true }
+const VIEW_DEFAULTS: StoredView = { comments: false, outline: true, fullWidth: true }
```

## Red

```
[1/1] [admin] › tests/document-canvas.spec.ts:475:3 › document canvas › first open: the document alone at the full width, no side section (7.627.00)
  1) [admin] › tests/document-canvas.spec.ts:475:3 › document canvas › first open: the document alone at the full width, no side section (7.627.00) 
    Error: canvas-first-open: <e2e-out>/screens/admin-dark-canvas-first-open.png
    expect(received).toEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    - Array []
    + Array [
    +   "Error: no outline",
    + ]
  1 failed
    [admin] › tests/document-canvas.spec.ts:475:3 › document canvas › first open: the document alone at the full width, no side section (7.627.00) 
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone (each on a fresh mock):

```
[1/1] [admin] › tests/document-canvas.spec.ts:475:3 › document canvas › first open: the document alone at the full width, no side section (7.627.00)
  1 passed (4.3s)
```

```
[1/1] [admin] › tests/document-canvas.spec.ts:475:3 › document canvas › first open: the document alone at the full width, no side section (7.627.00)
  1 passed (4.3s)
```

```
[1/1] [admin] › tests/document-canvas.spec.ts:475:3 › document canvas › first open: the document alone at the full width, no side section (7.627.00)
  1 passed (4.4s)
```

## Reasons

- **tests_item**: the test pins one of 7.627.00 (the document page opens as the document alone)'s rules, the one the break above breaks (without a stored choice the document page opens with Contents shown, as before 7.627.00, not the document alone).
- **real_path**: it drives the product's own code (usePageView.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a playwright test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree fd23de09 at 30e8fe5f733fa6d349793a5936af605babfc3928 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
