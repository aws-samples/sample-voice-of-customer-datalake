---
item: 7.606.00
test: voc-datalake/frontend/src/components/SourcesManager/erasurePanels.moved.test.tsx::ErasurePanel once moved > sends an email as the deployment and an author in the current workspace
digest: 65f6c5fdf8abd9a8a1da21c3cd57d634c74aca51a6f164b9e7531cd83ff4b993
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: fc2b52645d923349e0a3b9be8e022dd1a95a614f
tree: 16b65fbaad249265846f20a8538b88377f28854b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's (e4) follow-up (TENETS D5): once the deployment has moved into default, Administration's "Delete all data from a source" still sent the erasure as the deployment's, which the server…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/erasurePanels.moved.test.tsx -t '^ErasurePanel once moved > sends an email as the deployment and an author in the current workspace$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

Once moved, the start passes 'email' instead of the chosen field, so every erasure (author, source id, CSV row) goes deployment-wide.

```diff
--- a/voc-datalake/frontend/src/components/SourcesManager/ErasurePanel.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/ErasurePanel.tsx
@@ -210,1 +210,1 @@
-      <button type="button" onClick={() => setConfirming(personErasureScope(field, moved))}
+      <button type="button" onClick={() => setConfirming(personErasureScope('email', moved))}  // voc-eval break
```

## Red

```
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx (28 tests | 1 failed | 27 skipped) 5500ms
   ❯ ErasurePanel once moved (6)
     × sends an email as the deployment and an author in the current workspace 5498ms
 Test Files  1 failed (1)
      Tests  1 failed | 27 skipped (28)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/components/SourcesManager/erasurePanels.moved.test.tsx > ErasurePanel once moved > sends an email as the deployment and an author in the current workspace
AssertionError: expected [ 'deployment' ] to strictly equal [ 'deployment', 'workspace' ]
- Expected
+ Received
-   "workspace",
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx:309:55
 ❯ runWithExpensiveErrorDiagnosticsDisabled node_modules/@testing-library/dom/dist/config.js:47:12
 ❯ checkCallback node_modules/@testing-library/dom/dist/wait-for.js:124:77
 ❯ Timeout.checkRealTimersCallback node_modules/@testing-library/dom/dist/wait-for.js:118:16
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > ErasurePanel once moved > sends an email as the deployment and an author in the current workspace 573ms
 Test Files  1 passed (1)
      Tests  1 passed | 27 skipped (28)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > ErasurePanel once moved > sends an email as the deployment and an author in the current workspace 454ms
 Test Files  1 passed (1)
      Tests  1 passed | 27 skipped (28)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > ErasurePanel once moved > sends an email as the deployment and an author in the current workspace 467ms
 Test Files  1 passed (1)
      Tests  1 passed | 27 skipped (28)
```

## Reasons

- **Tests the item.** Sends an email as the deployment and an author in the current workspace.
- **Real path.** A realistic hard-coding that would widen an author erasure from the current workspace to the whole deployment.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (once moved, the start passes 'email' instead of the chosen field, so every erasure (author, source id, CSV row) goes deployment-wide), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 on voc-lead's carry at 83655e7cd (7.606.00, (e4) with its review follow-up). The break is the product break this test was pre-judged on in (e4)'s commit 1 or 2 (GO), placed in today's file.
- **Refitted** by voc-eval2/1 at fc2b52645: the Break above is the earlier one's rule on the code as 7.613.00 left it ('email' passed for the chosen field where the dialog's scope is now decided, on Erase); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree 16b65fba at fc2b52645d923349e0a3b9be8e022dd1a95a614f (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
