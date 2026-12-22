---
item: 7.627.00
test: voc-datalake/frontend/e2e/tests/document-canvas.spec.ts::document canvas > focus view keeps a draft: entering and leaving with unsaved changes asks nothing and loses nothing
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
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/document-canvas.spec.ts -g '(^| )document canvas focus view keeps a draft: entering and leaving with unsaved changes asks nothing and loses nothing$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (30e8fe5f7 with 7.627.00's first parts applied, unstaged: voc-mp-d's items 1 to 4 and the avatars, and voc-mp-g's items 2, 7, 6, 3a and 3b and the canvas spec's fix) at 30e8fe5f733fa6d349793a5936af605babfc3928 (tree fd23de09), the gate's own pinned command. The author's tree was not edited.

## Break

Entering full screen with unsaved changes counts as leaving the document, so the Unsaved changes dialog appears. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/ProjectDetail/documentAdapter.ts
+++ b/voc-datalake/frontend/src/pages/ProjectDetail/documentAdapter.ts
@@ -95,1 +95,1 @@
-      isSameDocument: onlyDocumentViewChanged,
+      isSameDocument: undefined,
```

## Red

```
[1/1] [admin] › tests/document-canvas.spec.ts:691:3 › document canvas › focus view keeps a draft: entering and leaving with unsaved changes asks nothing and loses nothing
  1) [admin] › tests/document-canvas.spec.ts:691:3 › document canvas › focus view keeps a draft: entering and leaving with unsaved changes asks nothing and loses nothing 
    Error: canvas-focus-draft: <e2e-out>/screens/admin-dark-canvas-focus-draft.png
    expect(received).toEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    - Array []
    + Array [
    +   "Error: expect(locator).toBeVisible() failed",
    + ]
  1 failed
    [admin] › tests/document-canvas.spec.ts:691:3 › document canvas › focus view keeps a draft: entering and leaving with unsaved changes asks nothing and loses nothing 
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone (each on a fresh mock):

```
[1/1] [admin] › tests/document-canvas.spec.ts:691:3 › document canvas › focus view keeps a draft: entering and leaving with unsaved changes asks nothing and loses nothing
  1 passed (5.4s)
```

```
[1/1] [admin] › tests/document-canvas.spec.ts:691:3 › document canvas › focus view keeps a draft: entering and leaving with unsaved changes asks nothing and loses nothing
  1 passed (5.4s)
```

```
[1/1] [admin] › tests/document-canvas.spec.ts:691:3 › document canvas › focus view keeps a draft: entering and leaving with unsaved changes asks nothing and loses nothing
  1 passed (5.3s)
```

## Reasons

- **tests_item**: the test pins one of 7.627.00 (the document canvas on the mock, and the prototype frame's height and reveal)'s rules, the one the break above breaks (entering full screen with unsaved changes counts as leaving the document, so the Unsaved changes dialog appears).
- **real_path**: it drives the product's own code (documentAdapter.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a playwright test the gate's own command runs, named by itself.
