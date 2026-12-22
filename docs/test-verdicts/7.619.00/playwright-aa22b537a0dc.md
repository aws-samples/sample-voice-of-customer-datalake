---
item: 7.619.00
test: voc-datalake/frontend/e2e/tests/prototype-frame-height.spec.ts::a prototype's live preview is brought into view when it is to be used (7.619.00) > at 1440 × 772 Add a step brings the frame into view, where the element is picked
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



## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/prototype-frame-height.spec.ts -g '(^| )a prototype'"'"'s live preview is brought into view when it is to be used \(7\.619\.00\) at 1440 × 772 Add a step brings the frame into view, where the element is picked$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (d127bfa7c with every 7.619.00 hand-over through voc-mp-g's 08:26 frame reveal applied, unstaged) at d127bfa7cfe6f8d85747997b9885d2978e8e367a (tree b604a50a), the gate's own pinned command. The author's tree was not edited.

## Break

Add a step (an element to pick in the frame) no longer tells the page, so the frame is not brought into view. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/components/PrototypePins/useWalkthroughHost.ts
+++ b/voc-datalake/frontend/src/components/PrototypePins/useWalkthroughHost.ts
@@ -125,2 +125,1 @@
-    postToWalkthrough(target, { action: 'pick' })
-    startRef.current()
+    postToWalkthrough(target, { action: 'pick' })
```

## Red

```
[1/1] [admin] › tests/prototype-frame-height.spec.ts:121:3 › a prototype's live preview is brought into view when it is to be used (7.619.00) › at 1440 × 772 Add a step brings the frame into view, where the element is picked
  1) [admin] › tests/prototype-frame-height.spec.ts:121:3 › a prototype's live preview is brought into view when it is to be used (7.619.00) › at 1440 × 772 Add a step brings the frame into view, where the element is picked 
    Error: expect(received).toBeGreaterThanOrEqual(expected)
    Expected: >= 600
    Received:    335.265625
    - Timeout 5000ms exceeded while waiting on the predicate
      94 |   expect((await shownIn(page)).shown).toBeLessThan(600)   // (not vacuous: the frame starts low on the page)
    > 96 |   await expect.poll(async () => (await shownIn(page)).shown, { timeout: 5_000 }).toBeGreaterThanOrEqual(600)
      97 |   expect((await shownIn(page)).top).toBeGreaterThanOrEqual(0)
  1 failed
    [admin] › tests/prototype-frame-height.spec.ts:121:3 › a prototype's live preview is brought into view when it is to be used (7.619.00) › at 1440 × 772 Add a step brings the frame into view, where the element is picked 
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone (each on a fresh mock):

```
[1/1] [admin] › tests/prototype-frame-height.spec.ts:121:3 › a prototype's live preview is brought into view when it is to be used (7.619.00) › at 1440 × 772 Add a step brings the frame into view, where the element is picked
  1 passed (5.3s)
```

```
[1/1] [admin] › tests/prototype-frame-height.spec.ts:121:3 › a prototype's live preview is brought into view when it is to be used (7.619.00) › at 1440 × 772 Add a step brings the frame into view, where the element is picked
  1 passed (5.2s)
```

```
[1/1] [admin] › tests/prototype-frame-height.spec.ts:121:3 › a prototype's live preview is brought into view when it is to be used (7.619.00) › at 1440 × 772 Add a step brings the frame into view, where the element is picked
  1 passed (5.1s)
```

## Reasons

- **tests_item**: the test pins one of 7.619.00 (a prototype's frame brought into view when the editor or the tester pins opens, and on Add a step)'s rules, the one the break above breaks (add a step (an element to pick in the frame) no longer tells the page, so the frame is not brought into view).
- **real_path**: it drives the product's own code (useWalkthroughHost.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a playwright test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree fd23de09 at 30e8fe5f733fa6d349793a5936af605babfc3928 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
