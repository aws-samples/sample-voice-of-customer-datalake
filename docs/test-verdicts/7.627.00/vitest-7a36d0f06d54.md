---
item: 7.627.00
test: voc-datalake/frontend/src/pages/ProjectDetail/DocumentsTab.sections.test.tsx::DocumentsTab New per section: the build > follows the server's methodology when it says the build is blocked
digest: 7ce9c9374185bb26c6bb823fea77c3088ac8a27c19398208566350f446005296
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/ProjectDetail/DocumentsTab.sections.test.tsx -t '^DocumentsTab New per section: the build > follows the server'"'"'s methodology when it says the build is blocked$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (30e8fe5f7 with 7.627.00's first and second parts applied, unstaged: voc-mp-d's items 1 to 4 and the avatars, and voc-mp-g's items 2, 7, 6, 3a and 3b and the canvas spec's fix) at 30e8fe5f733fa6d349793a5936af605babfc3928 (tree fd23de09), the gate's own pinned command. The author's tree was not edited.

## Break

The Documents tab no longer passes the server's methodology, so the build is offered from the local reading even when the server says it is blocked. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/ProjectDetail/DocumentsTab.tsx
+++ b/voc-datalake/frontend/src/pages/ProjectDetail/DocumentsTab.tsx
@@ -108,1 +108,1 @@
-  const overview = deriveOverviewState({ personas: [], documents, productDocs, methodology })
+  const overview = deriveOverviewState({ personas: [], documents, productDocs })
```

## Red

```
 ❯ src/pages/ProjectDetail/DocumentsTab.sections.test.tsx (13 tests | 1 failed | 12 skipped) 442ms
   ❯ DocumentsTab New per section: the build (3)
     × follows the server's methodology when it says the build is blocked 439ms
 Test Files  1 failed (1)
      Tests  1 failed | 12 skipped (13)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/pages/ProjectDetail/DocumentsTab.sections.test.tsx > DocumentsTab New per section: the build > follows the server's methodology when it says the build is blocked
AssertionError: expected null to be 'true' // Object.is equality
- Expected:
+ Received:
 ❯ src/pages/ProjectDetail/DocumentsTab.sections.test.tsx:163:69
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/pages/ProjectDetail/DocumentsTab.sections.test.tsx > DocumentsTab New per section: the build > follows the server's methodology when it says the build is blocked 361ms
 Test Files  1 passed (1)
      Tests  1 passed | 12 skipped (13)
```

```
 ✓ src/pages/ProjectDetail/DocumentsTab.sections.test.tsx > DocumentsTab New per section: the build > follows the server's methodology when it says the build is blocked 286ms
 Test Files  1 passed (1)
      Tests  1 passed | 12 skipped (13)
```

```
 ✓ src/pages/ProjectDetail/DocumentsTab.sections.test.tsx > DocumentsTab New per section: the build > follows the server's methodology when it says the build is blocked 356ms
 Test Files  1 passed (1)
      Tests  1 passed | 12 skipped (13)
```

## Reasons

- **tests_item**: the test pins one of 7.627.00 (the owner's items 7, 6, 3a and 3b: the card row, every section's New, the prototype's designed length and its actions bar)'s rules, the one the break above breaks (the Documents tab no longer passes the server's methodology, so the build is offered from the local reading even when the server says it is blocked).
- **real_path**: it drives the product's own code (DocumentsTab.tsx) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
