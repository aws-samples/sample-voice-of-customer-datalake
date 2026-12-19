---
item: 7.617.00
test: voc-datalake/frontend/e2e/tests/prototype-frame-height.spec.ts::a prototype's live preview is tall enough to use > at 1440 on a laptop's height the frame is at least 600 px tall
digest: 25cfe0e6d3542724ac33bf9fd34de5de5f142b97c6d374189c6aeae755fa435b
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 243444ff4c3751aeb0bdd501a5eb4e780fb693d0
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A workspace's product agents run in it, each run reading its own workspace and acting as its owner, woken by a registry of the workspaces with an agent on. Fable 5.2's price is read from the AWS Pric…

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/prototype-frame-height.spec.ts -g '(^| )a prototype'"'"'s live preview is tall enough to use at 1440 on a laptop'"'"'s height the frame is at least 600 px tall$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with every 7.617.00 hand-over through the 21:37 frame fix applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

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
[1/1] [admin] › tests/prototype-frame-height.spec.ts:58:3 › a prototype's live preview is tall enough to use › at 1440 on a laptop's height the frame is at least 600 px tall
  1) [admin] › tests/prototype-frame-height.spec.ts:58:3 › a prototype's live preview is tall enough to use › at 1440 on a laptop's height the frame is at least 600 px tall 
    Error: expect(received).toBeGreaterThanOrEqual(expected)
    Expected: >= 600
    Received:    279.375
    > 60 |     expect((await frameAt(page, 1440, LAPTOP_HEIGHT)).frame).toBeGreaterThanOrEqual(600)
  1 failed
    [admin] › tests/prototype-frame-height.spec.ts:58:3 › a prototype's live preview is tall enough to use › at 1440 on a laptop's height the frame is at least 600 px tall 
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone (each on a fresh mock):

```
[1/1] [admin] › tests/prototype-frame-height.spec.ts:58:3 › a prototype's live preview is tall enough to use › at 1440 on a laptop's height the frame is at least 600 px tall
  1 passed (4.6s)
```

```
[1/1] [admin] › tests/prototype-frame-height.spec.ts:58:3 › a prototype's live preview is tall enough to use › at 1440 on a laptop's height the frame is at least 600 px tall
  1 passed (4.8s)
```

```
[1/1] [admin] › tests/prototype-frame-height.spec.ts:58:3 › a prototype's live preview is tall enough to use › at 1440 on a laptop's height the frame is at least 600 px tall
  1 passed (4.7s)
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (the prototype's preview on a laptop, the owner's priority 0)'s rules, the one the break above breaks (from lg the frame's row has no height of its own again (the 214 px strip of the owner's bug)).
- **real_path**: it drives the product's own code (PrototypePinsReview.tsx) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion or expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a playwright test the gate's own command runs, named by itself.
