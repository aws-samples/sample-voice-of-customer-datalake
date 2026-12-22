---
item: 7.627.00
test: voc-datalake/frontend/e2e/tests/prototype-frame-height.spec.ts::a prototype's live preview is tall enough to use > at 1440 on a laptop's height the frame is at least 600 px tall
digest: 670aa3a662ffeb72036f344c54cb59b8d819a3c46d79342f33f9979c976c1817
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
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/prototype-frame-height.spec.ts -g '(^| )a prototype'"'"'s live preview is tall enough to use at 1440 on a laptop'"'"'s height the frame is at least 600 px tall$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (30e8fe5f7 with 7.627.00's first parts applied, unstaged: voc-mp-d's items 1 to 4 and the avatars, and voc-mp-g's items 2, 7, 6, 3a and 3b and the canvas spec's fix) at 30e8fe5f733fa6d349793a5936af605babfc3928 (tree fd23de09), the gate's own pinned command. The author's tree was not edited.

## Break

From lg the frame's row loses its own height, so on a laptop's 772 px window the preview shrinks to a thin strip far under 600 px. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/components/PrototypePins/PrototypePinsReview.tsx
+++ b/voc-datalake/frontend/src/components/PrototypePins/PrototypePinsReview.tsx
@@ -47,1 +47,1 @@
-const ROW_CLASS = 'flex-1 overflow-hidden flex flex-col lg:flex-row gap-3 min-h-0 lg:flex-none lg:h-[min(calc(100vh-10rem),900px)]'
+const ROW_CLASS = 'flex-1 overflow-hidden flex flex-col lg:flex-row gap-3 min-h-0'
```

## Red

```
[1/1] [admin] › tests/prototype-frame-height.spec.ts:207:3 › a prototype's live preview is tall enough to use › at 1440 on a laptop's height the frame is at least 600 px tall
  1) [admin] › tests/prototype-frame-height.spec.ts:207:3 › a prototype's live preview is tall enough to use › at 1440 on a laptop's height the frame is at least 600 px tall 
    Error: expect(received).toBeGreaterThanOrEqual(expected)
    Expected: >= 600
    Received:    283.375
    > 209 |     expect((await frameAt(page, 1440, LAPTOP_HEIGHT)).frame).toBeGreaterThanOrEqual(600)
  1 failed
    [admin] › tests/prototype-frame-height.spec.ts:207:3 › a prototype's live preview is tall enough to use › at 1440 on a laptop's height the frame is at least 600 px tall 
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone (each on a fresh mock):

```
[1/1] [admin] › tests/prototype-frame-height.spec.ts:207:3 › a prototype's live preview is tall enough to use › at 1440 on a laptop's height the frame is at least 600 px tall
  1 passed (4.9s)
```

```
[1/1] [admin] › tests/prototype-frame-height.spec.ts:207:3 › a prototype's live preview is tall enough to use › at 1440 on a laptop's height the frame is at least 600 px tall
  1 passed (4.9s)
```

```
[1/1] [admin] › tests/prototype-frame-height.spec.ts:207:3 › a prototype's live preview is tall enough to use › at 1440 on a laptop's height the frame is at least 600 px tall
  1 passed (4.9s)
```

## Reasons

- **tests_item**: the test pins one of 7.627.00 (the document canvas on the mock, and the prototype frame's height and reveal)'s rules, the one the break above breaks (from lg the frame's row loses its own height, so on a laptop's 772 px window the preview shrinks to a thin strip far under 600 px).
- **real_path**: it drives the product's own code (PrototypePinsReview.tsx) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a playwright test the gate's own command runs, named by itself.
