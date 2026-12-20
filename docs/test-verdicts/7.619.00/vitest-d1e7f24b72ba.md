---
item: 7.619.00
test: voc-datalake/frontend/src/components/PrototypePins/PrototypeWalkthroughHost.test.tsx::the walkthrough host > brings the frame into view when it is to be used (7.619.00) > opening the walkthrough editor brings it into view; closing it does not
digest: d692dccd6462799e66ef7d9630e8a1b36fc96b4552003b8f5f978cd5bfc84b61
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/PrototypePins/PrototypeWalkthroughHost.test.tsx -t '^the walkthrough host > brings the frame into view when it is to be used \(7\.619\.00\) > opening the walkthrough editor brings it into view; closing it does not$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (d127bfa7c with every 7.619.00 hand-over through voc-mp-g's 08:26 frame reveal applied, unstaged) at d127bfa7cfe6f8d85747997b9885d2978e8e367a (tree b604a50a), the gate's own pinned command. The author's tree was not edited.

## Break

Opening the walkthrough editor no longer brings the prototype's frame into view. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/components/PrototypePins/PrototypePinsReview.tsx
+++ b/voc-datalake/frontend/src/components/PrototypePins/PrototypePinsReview.tsx
@@ -125,1 +125,1 @@
-          editable={editorSave !== undefined} editorOpen={editorOpen} onEditor={() => { toggleBeside(editorOpen, setEditorOpen) }} />
+          editable={editorSave !== undefined} editorOpen={editorOpen} onEditor={() => { setEditorOpen(!editorOpen) }} />
```

## Red

```
 ❯ src/components/PrototypePins/PrototypeWalkthroughHost.test.tsx (8 tests | 1 failed | 7 skipped) 107ms
   ❯ the walkthrough host (8)
     ❯ brings the frame into view when it is to be used (7.619.00) (3)
       × opening the walkthrough editor brings it into view; closing it does not 106ms
 Test Files  1 failed (1)
      Tests  1 failed | 7 skipped (8)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/components/PrototypePins/PrototypeWalkthroughHost.test.tsx > the walkthrough host > brings the frame into view when it is to be used (7.619.00) > opening the walkthrough editor brings it into view; closing it does not
AssertionError: expected [] to strictly equal [ [ { block: 'nearest' } ] ]
- Expected
+ Received
- [
-   [
-     {
-       "block": "nearest",
-     },
-   ],
- ]
+ []
 ❯ src/components/PrototypePins/PrototypeWalkthroughHost.test.tsx:116:37
    118|       expect(scrolled()).toHaveBeenCalledTimes(1)
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/components/PrototypePins/PrototypeWalkthroughHost.test.tsx > the walkthrough host > brings the frame into view when it is to be used (7.619.00) > opening the walkthrough editor brings it into view; closing it does not 108ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

```
 ✓ src/components/PrototypePins/PrototypeWalkthroughHost.test.tsx > the walkthrough host > brings the frame into view when it is to be used (7.619.00) > opening the walkthrough editor brings it into view; closing it does not 115ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

```
 ✓ src/components/PrototypePins/PrototypeWalkthroughHost.test.tsx > the walkthrough host > brings the frame into view when it is to be used (7.619.00) > opening the walkthrough editor brings it into view; closing it does not 115ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

## Reasons

- **tests_item**: the test pins one of 7.619.00 (a prototype's frame brought into view when the editor or the tester pins opens, and on Add a step)'s rules, the one the break above breaks (opening the walkthrough editor no longer brings the prototype's frame into view).
- **real_path**: it drives the product's own code (PrototypePinsReview.tsx) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
