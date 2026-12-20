---
item: 7.618.00
test: voc-datalake/frontend/e2e/tests/prototype-frame-height.spec.ts::a prototype's live preview is tall enough to use > at 1024 on a laptop's height the frame is at least 600 px tall
digest: 826b4654357f14df9ec657c66fd8608f8cb827fdf98e334b9fbaaca0c55d1034
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: d127bfa7cfe6f8d85747997b9885d2978e8e367a
tree: b604a50a75e1d099a2d48661a789a48b64819aa7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item



## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/prototype-frame-height.spec.ts -g '(^| )a prototype'"'"'s live preview is tall enough to use at 1024 on a laptop'"'"'s height the frame is at least 600 px tall$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (0e0dec2a1 with voc-mp-d's seven, voc-mp-g's resume-mark pin, frame wait and cursor v3, and voc-mp-e's S1 applied) at 0e0dec2a1a08758359667afb74b4ccca69b7b499 (tree 15c13dce), the gate's own pinned command. The author's tree was not edited.

## Break

From lg the frame's row has no height of its own again (the 214 px strip of the owner's bug). In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/components/PrototypePins/PrototypePinsReview.tsx
+++ b/voc-datalake/frontend/src/components/PrototypePins/PrototypePinsReview.tsx
@@ -44,1 +44,1 @@
-const ROW_CLASS = 'flex-1 overflow-hidden flex flex-col lg:flex-row gap-3 min-h-0 lg:flex-none lg:h-[min(calc(100vh-10rem),900px)]'
+const ROW_CLASS = 'flex-1 overflow-hidden flex flex-col lg:flex-row gap-3 min-h-0'
```

## Red

```
[1/1] [admin] › tests/prototype-frame-height.spec.ts:139:3 › a prototype's live preview is tall enough to use › at 1024 on a laptop's height the frame is at least 600 px tall
  1) [admin] › tests/prototype-frame-height.spec.ts:139:3 › a prototype's live preview is tall enough to use › at 1024 on a laptop's height the frame is at least 600 px tall 
    Error: expect(received).toBeGreaterThanOrEqual(expected)
    Expected: >= 600
    Received:    150
    > 141 |     expect((await frameAt(page, 1024, LAPTOP_HEIGHT)).frame).toBeGreaterThanOrEqual(600)
  1 failed
    [admin] › tests/prototype-frame-height.spec.ts:139:3 › a prototype's live preview is tall enough to use › at 1024 on a laptop's height the frame is at least 600 px tall 
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone (each on a fresh mock):

```
[1/1] [admin] › tests/prototype-frame-height.spec.ts:139:3 › a prototype's live preview is tall enough to use › at 1024 on a laptop's height the frame is at least 600 px tall
  1 passed (8.5s)
```

```
[1/1] [admin] › tests/prototype-frame-height.spec.ts:139:3 › a prototype's live preview is tall enough to use › at 1024 on a laptop's height the frame is at least 600 px tall
  1 passed (8.6s)
```

```
[1/1] [admin] › tests/prototype-frame-height.spec.ts:139:3 › a prototype's live preview is tall enough to use › at 1024 on a laptop's height the frame is at least 600 px tall
  1 passed (8.5s)
```

## Reasons

- **tests_item**: the test pins one of 7.618.00 (the registry's resume pin and the prototype's preview at 1024)'s rules, the one the break above breaks (from lg the frame's row has no height of its own again (the 214 px strip of the owner's bug)).
- **real_path**: it drives the product's own code (PrototypePinsReview.tsx) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion or expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a playwright test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree b604a50a at d127bfa7cfe6f8d85747997b9885d2978e8e367a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
