---
item: 7.613.00
test: voc-datalake/frontend/src/components/SourcesManager/erasurePanels.moved.test.tsx::a tab loaded before the move, once the deployment has moved (7.613.00) > never sends an erasure by email from a stale page further than its confirmation said, then sends it as shown
digest: 6ddccb5a34bc3bb8724a3d1df49ccd0de495d2c41e0bdec1cc65c5b727b1c9ce
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's two of 12-17: an erasure of one person by source id can be started in every workspace, a source with no profile included; and an erasure panel left open across M3's move reads the move ag…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/erasurePanels.moved.test.tsx -t '^a tab loaded before the move, once the deployment has moved \(7\.613\.00\) > never sends an erasure by email from a stale page further than its confirmation said, then sends it as shown$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's 7.613.00 tip fc2b52645d923349e0a3b9be8e022dd1a95a614f (tree 16b65fba), the gate's own pinned command. The author's tree was not edited.

## Break

The person panel's start compared with the page's state, not the dialog's. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/components/SourcesManager/ErasurePanel.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/ErasurePanel.tsx
@@ -194,1 +194,1 @@
-    if (personErasureScope(field, (await readMoveAgain(queryClient)).moved) !== drawn.scope) throw new Error(t('scopeChanged'))
+    // (no scope check)  voc-eval2 break
```

## Red

```
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx (42 tests | 1 failed | 41 skipped) 5326ms
   ❯ a tab loaded before the move, once the deployment has moved (7.613.00) (8)
     × never sends an erasure by email from a stale page further than its confirmation said, then sends it as shown 5324ms
 Test Files  1 failed (1)
      Tests  1 failed | 41 skipped (42)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/components/SourcesManager/erasurePanels.moved.test.tsx > a tab loaded before the move, once the deployment has moved (7.613.00) > never sends an erasure by email from a stale page further than its confirmation said, then sends it as shown
TestingLibraryElementError: Unable to find an element with the text: /would reach more than it said/. This could be because the text is broken up by multiple elements. In this case, you can provide a function for your text matcher to make your matcher more flexible.
 ❯ waitForWrapper node_modules/@testing-library/dom/dist/wait-for.js:163:27
 ❯ node_modules/@testing-library/dom/dist/query-helpers.js:86:33
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx:636:39
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > a tab loaded before the move, once the deployment has moved (7.613.00) > never sends an erasure by email from a stale page further than its confirmation said, then sends it as shown 340ms
 Test Files  1 passed (1)
      Tests  1 passed | 41 skipped (42)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > a tab loaded before the move, once the deployment has moved (7.613.00) > never sends an erasure by email from a stale page further than its confirmation said, then sends it as shown 347ms
 Test Files  1 passed (1)
      Tests  1 passed | 41 skipped (42)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > a tab loaded before the move, once the deployment has moved (7.613.00) > never sends an erasure by email from a stale page further than its confirmation said, then sends it as shown 339ms
 Test Files  1 passed (1)
      Tests  1 passed | 41 skipped (42)
```

## Reasons

- **tests_item**: the test pins one of 7.613.00 (a person's erasure by source id in every workspace; a stale panel reads the move again)'s rules, the one the break above breaks (the person panel's start compared with the page's state, not the dialog's).
- **real_path**: it drives the product's own code (ErasurePanel.tsx) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own `findByText` of the refusal ("would reach more than it said") never finds it.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Refitted** by voc-eval2/1 at 227b080bb: the Break above is the earlier one's rule on the code as 7.614.00 left it (the start's check of the move read again removed, its drawn scope now `drawn.scope` (7.614.00)); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
