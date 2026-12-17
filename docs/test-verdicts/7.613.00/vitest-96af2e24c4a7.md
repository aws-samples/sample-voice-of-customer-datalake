---
item: 7.613.00
test: voc-datalake/frontend/src/components/SourcesManager/erasurePanels.moved.test.tsx::a tab loaded before the move, once the deployment has moved (7.613.00) > shows the person panel's moved form once focused again: an email reaches every workspace
digest: e09403b092a2c867c868acd3a94ef37e8802fc08af85c462fffc44a88ab95210
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 1745a8fdfcb99795c833856f5bb036d979acc1d7
tree: 091c182ff00887fee02750d2e6244799a5db9e7d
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/erasurePanels.moved.test.tsx -t '^a tab loaded before the move, once the deployment has moved \(7\.613\.00\) > shows the person panel'"'"'s moved form once focused again: an email reaches every workspace$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's 7.613.00 carry 1745a8fdfcb99795c833856f5bb036d979acc1d7 (tree 091c182f), the gate's own pinned command. The author's tree was not edited.

## Break

The person panel no longer reads the move again on focus. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/components/SourcesManager/ErasurePanel.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/ErasurePanel.tsx
@@ -160,3 +160,3 @@
-  const queryClient = useQueryClient()
-  useMoveReadOnFocus()
-  const { data: jobs = [] } = useErasureJobs()
+  const queryClient = useQueryClient()
+  // (no focus read)
+  const { data: jobs = [] } = useErasureJobs()
```

## Red

```
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx (20 tests | 1 failed | 19 skipped) 5750ms
   ❯ a tab loaded before the move, once the deployment has moved (7.613.00) (5)
     × shows the person panel's moved form once focused again: an email reaches every workspace 5744ms
 Test Files  1 failed (1)
      Tests  1 failed | 19 skipped (20)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/components/SourcesManager/erasurePanels.moved.test.tsx > a tab loaded before the move, once the deployment has moved (7.613.00) > shows the person panel's moved form once focused again: an email reaches every workspace
TestingLibraryElementError: Unable to find an element with the text: /also deletes this person's reviews in every workspace/. This could be because the text is broken up by multiple elements. In this case, you can provide a function for your text matcher to make your matcher more flexible.
 ❯ waitForWrapper node_modules/@testing-library/dom/dist/wait-for.js:163:27
 ❯ node_modules/@testing-library/dom/dist/query-helpers.js:86:33
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx:377:33
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > a tab loaded before the move, once the deployment has moved (7.613.00) > shows the person panel's moved form once focused again: an email reaches every workspace 968ms
 Test Files  1 passed (1)
      Tests  1 passed | 19 skipped (20)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > a tab loaded before the move, once the deployment has moved (7.613.00) > shows the person panel's moved form once focused again: an email reaches every workspace 685ms
 Test Files  1 passed (1)
      Tests  1 passed | 19 skipped (20)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > a tab loaded before the move, once the deployment has moved (7.613.00) > shows the person panel's moved form once focused again: an email reaches every workspace 829ms
 Test Files  1 passed (1)
      Tests  1 passed | 19 skipped (20)
```

## Reasons

- **tests_item**: the test pins one of 7.613.00 (a person's erasure by source id in every workspace; a stale panel reads the move again)'s rules, the one the break above breaks (the person panel no longer reads the move again on focus).
- **real_path**: it drives the product's own code (ErasurePanel.tsx) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own `findByText` of the every-workspace note (a testing-library query in the test's own expect line) never finds it. The read again served from the cache does the same.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
