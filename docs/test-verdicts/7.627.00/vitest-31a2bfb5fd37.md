---
item: 7.627.00
test: voc-datalake/frontend/src/pages/ProjectDetail/DocumentsTab.prototypeActions.test.tsx::a prototype's actions bar in the Documents tab > opens the assistant with its starter, and the feedback and revise dialogs
digest: e8b20694563d04b997bf5fbe641f5471017a8ffdc11390b2932050465e949ace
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/ProjectDetail/DocumentsTab.prototypeActions.test.tsx -t '^a prototype'"'"'s actions bar in the Documents tab > opens the assistant with its starter, and the feedback and revise dialogs$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (30e8fe5f7 with 7.627.00's first and second parts applied, unstaged: voc-mp-d's items 1 to 4 and the avatars, and voc-mp-g's items 2, 7, 6, 3a and 3b and the canvas spec's fix) at 30e8fe5f733fa6d349793a5936af605babfc3928 (tree fd23de09), the gate's own pinned command. The author's tree was not edited.

## Break

Edit with the assistant opens the assistant with an empty prompt instead of the prototype starter. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/ProjectDetail/DocumentPrototypeView.tsx
+++ b/voc-datalake/frontend/src/pages/ProjectDetail/DocumentPrototypeView.tsx
@@ -223,1 +223,1 @@
-      icon: Sparkles, run: () => { openAssistant({ prompt: t('documents.prototype.assistant.prompt') }) } },
+      icon: Sparkles, run: () => { openAssistant({ prompt: '' }) } },
```

## Red

```
 ❯ src/pages/ProjectDetail/DocumentsTab.prototypeActions.test.tsx (3 tests | 1 failed | 2 skipped) 386ms
   ❯ a prototype's actions bar in the Documents tab (3)
     × opens the assistant with its starter, and the feedback and revise dialogs 383ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/pages/ProjectDetail/DocumentsTab.prototypeActions.test.tsx > a prototype's actions bar in the Documents tab > opens the assistant with its starter, and the feedback and revise dialogs
AssertionError: expected "vi.fn()" to be called with arguments: [ Array(1) ]
Received:
-     "prompt": "Change this prototype: ",
+     "prompt": "",
 ❯ src/pages/ProjectDetail/DocumentsTab.prototypeActions.test.tsx:53:33
     53|     expect(mocks.openAssistant).toHaveBeenCalledWith({ prompt: 'Change…
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/pages/ProjectDetail/DocumentsTab.prototypeActions.test.tsx > a prototype's actions bar in the Documents tab > opens the assistant with its starter, and the feedback and revise dialogs 751ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/pages/ProjectDetail/DocumentsTab.prototypeActions.test.tsx > a prototype's actions bar in the Documents tab > opens the assistant with its starter, and the feedback and revise dialogs 617ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/pages/ProjectDetail/DocumentsTab.prototypeActions.test.tsx > a prototype's actions bar in the Documents tab > opens the assistant with its starter, and the feedback and revise dialogs 468ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **tests_item**: the test pins one of 7.627.00 (the owner's items 7, 6, 3a and 3b: the card row, every section's New, the prototype's designed length and its actions bar)'s rules, the one the break above breaks (edit with the assistant opens the assistant with an empty prompt instead of the prototype starter).
- **real_path**: it drives the product's own code (DocumentPrototypeView.tsx) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
