---
item: 7.617.00
test: voc-datalake/frontend/src/components/PrototypePins/useWalkthroughHost.test.ts::useWalkthroughHost > tells the page each time a walkthrough starts, so it can bring the frame into view (7.617.00)
digest: c0f81e6a493f21ce33046cd11c40a57f359774b5c0c67f3aa24346350248a0ed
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/PrototypePins/useWalkthroughHost.test.ts -t '^useWalkthroughHost > tells the page each time a walkthrough starts, so it can bring the frame into view \(7\.617\.00\)$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with every 7.617.00 hand-over through the 21:37 frame fix applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

The walkthrough host never tells the page a walkthrough started, so the frame is never brought into view. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/components/PrototypePins/useWalkthroughHost.ts
+++ b/voc-datalake/frontend/src/components/PrototypePins/useWalkthroughHost.ts
@@ -56,2 +56,2 @@
-  const startRef = useRef(onStart)
-  useLayoutEffect(() => { startRef.current = onStart })
+  const startRef = useRef(noop)
+  useLayoutEffect(() => { void onStart })
```

## Red

```
 ❯ src/components/PrototypePins/useWalkthroughHost.test.ts (4 tests | 1 failed | 3 skipped) 16ms
   ❯ useWalkthroughHost (4)
     × tells the page each time a walkthrough starts, so it can bring the frame into view (7.617.00) 15ms
 Test Files  1 failed (1)
      Tests  1 failed | 3 skipped (4)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/components/PrototypePins/useWalkthroughHost.test.ts > useWalkthroughHost > tells the page each time a walkthrough starts, so it can bring the frame into view (7.617.00)
AssertionError: expected [ +0, +0 ] to strictly equal [ +0, 3 ]
- Expected
+ Received
-   3,
+   0,
 ❯ src/components/PrototypePins/useWalkthroughHost.test.ts:70:47
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/components/PrototypePins/useWalkthroughHost.test.ts > useWalkthroughHost > tells the page each time a walkthrough starts, so it can bring the frame into view (7.617.00) 11ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/components/PrototypePins/useWalkthroughHost.test.ts > useWalkthroughHost > tells the page each time a walkthrough starts, so it can bring the frame into view (7.617.00) 11ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/components/PrototypePins/useWalkthroughHost.test.ts > useWalkthroughHost > tells the page each time a walkthrough starts, so it can bring the frame into view (7.617.00) 11ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (the prototype's preview on a laptop, the owner's priority 0)'s rules, the one the break above breaks (the walkthrough host never tells the page a walkthrough started, so the frame is never brought into view).
- **real_path**: it drives the product's own code (useWalkthroughHost.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion or expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
