---
item: 7.627.00
test: voc-datalake/frontend/src/components/DocumentCanvas/page/usePageView.test.tsx::usePageView > starts with no side section: the comments panel closed, Contents hidden and the full width on
digest: 03d81ab8e6a630e0282a3ecdc4b22182ee6e67ea378b36b01d6269175484eaea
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/DocumentCanvas/page/usePageView.test.tsx -t '^usePageView > starts with no side section: the comments panel closed, Contents hidden and the full width on$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (30e8fe5f7 with 7.627.00's first parts applied, unstaged: voc-mp-d's items 1 to 4 and the avatars' parts A and B, and voc-mp-g's item 2) at 30e8fe5f733fa6d349793a5936af605babfc3928 (tree fd23de09), the gate's own pinned command. The author's tree was not edited.

## Break

Without a stored choice the document page shows Contents, as before 7.627.00, not the document alone. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/components/DocumentCanvas/page/usePageView.ts
+++ b/voc-datalake/frontend/src/components/DocumentCanvas/page/usePageView.ts
@@ -40,1 +40,1 @@
-const VIEW_DEFAULTS: StoredView = { comments: false, outline: false, fullWidth: true }
+const VIEW_DEFAULTS: StoredView = { comments: false, outline: true, fullWidth: true }
```

## Red

```
 ❯ src/components/DocumentCanvas/page/usePageView.test.tsx (6 tests | 1 failed | 5 skipped) 16ms
   ❯ usePageView (6)
     × starts with no side section: the comments panel closed, Contents hidden and the full width on 14ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/components/DocumentCanvas/page/usePageView.test.tsx > usePageView > starts with no side section: the comments panel closed, Contents hidden and the full width on
AssertionError: expected { Object (comments, outline, ...) } to strictly equal { comments: false, …(2) }
- Expected
+ Received
-   "outline": false,
+   "outline": true,
 ❯ src/components/DocumentCanvas/page/usePageView.test.tsx:47:38
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/components/DocumentCanvas/page/usePageView.test.tsx > usePageView > starts with no side section: the comments panel closed, Contents hidden and the full width on 10ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/components/DocumentCanvas/page/usePageView.test.tsx > usePageView > starts with no side section: the comments panel closed, Contents hidden and the full width on 10ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/components/DocumentCanvas/page/usePageView.test.tsx > usePageView > starts with no side section: the comments panel closed, Contents hidden and the full width on 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **tests_item**: the test pins one of 7.627.00 (the document page opens as the document alone)'s rules, the one the break above breaks (without a stored choice the document page shows Contents, as before 7.627.00, not the document alone).
- **real_path**: it drives the product's own code (usePageView.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
