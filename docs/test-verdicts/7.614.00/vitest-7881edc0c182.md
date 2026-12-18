---
item: 7.614.00
test: voc-datalake/frontend/src/components/SourcesManager/erasurePanels.moved.test.tsx::ErasurePanel once moved > an open dialog keeps the source it was drawn with when the list is read again under it (7.614.00)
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

The end-to-end pass on a test deployment, its bugs fixed: a workspace's export holds its own settings and Radar rows; the shared-data note names no projects once they are the workspace's own; the imp…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/erasurePanels.moved.test.tsx -t '^ErasurePanel once moved > an open dialog keeps the source it was drawn with when the list is read again under it \(7\.614\.00\)$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's 7.614.00 tree (227b080bb with its unstaged review patch, seed and version) at 227b080bbdb46ed9154653cc253ee8b0c3c85336 (tree fac0c80e), the gate's own pinned command. The author's tree was not edited.

## Break

The start sending the live source, not the one the dialog was drawn with. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/components/SourcesManager/ErasurePanel.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/ErasurePanel.tsx
@@ -196,1 +196,1 @@
-      { field, value: value.trim(), source: drawn.source, legal_basis: legalBasis.trim() }, drawn.scope)
+      { field, value: value.trim(), source, legal_basis: legalBasis.trim() }, drawn.scope)
```

## Red

```
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx (42 tests | 1 failed | 41 skipped) 371ms
   ❯ ErasurePanel once moved (8)
     × an open dialog keeps the source it was drawn with when the list is read again under it (7.614.00) 369ms
 Test Files  1 failed (1)
      Tests  1 failed | 41 skipped (42)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/components/SourcesManager/erasurePanels.moved.test.tsx > ErasurePanel once moved > an open dialog keeps the source it was drawn with when the list is read again under it (7.614.00)
AssertionError: expected [ true, { field: 'author', …(2) } ] to match object [ true, { field: 'author', …(2) } ]
- Expected
+ Received
-     "source": "web_reviews_example",
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx:543:26
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > ErasurePanel once moved > an open dialog keeps the source it was drawn with when the list is read again under it (7.614.00) 362ms
 Test Files  1 passed (1)
      Tests  1 passed | 41 skipped (42)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > ErasurePanel once moved > an open dialog keeps the source it was drawn with when the list is read again under it (7.614.00) 368ms
 Test Files  1 passed (1)
      Tests  1 passed | 41 skipped (42)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > ErasurePanel once moved > an open dialog keeps the source it was drawn with when the list is read again under it (7.614.00) 365ms
 Test Files  1 passed (1)
      Tests  1 passed | 41 skipped (42)
```

## Reasons

- **tests_item**: the test pins one of 7.614.00 (the erasure review's fixes; the workspace export's settings and Radar)'s rules, the one the break above breaks (the start sending the live source, not the one the dialog was drawn with).
- **real_path**: it drives the product's own code (ErasurePanel.tsx) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its `toMatchObject` of the POST gets the author's erasure without its source; the dialog drawn without the chosen source turns it red at the same line.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
