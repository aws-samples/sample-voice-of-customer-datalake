---
item: 7.606.00
test: voc-datalake/frontend/src/components/SourcesManager/erasurePanels.moved.test.tsx::ErasurePanel once moved > sends an email as the deployment and an author in the current workspace
digest: e09403b092a2c867c868acd3a94ef37e8802fc08af85c462fffc44a88ab95210
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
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
@@ -172,1 +172,1 @@
-  }, personErasureScope(field, (await readMoveAgain(queryClient)).moved)), {
+  }, personErasureScope('email', (await readMoveAgain(queryClient)).moved)), {  // voc-eval break
```

## Red

```
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx (20 tests | 1 failed | 19 skipped) 6027ms
   ❯ ErasurePanel once moved (6)
     × sends an email as the deployment and an author in the current workspace 6025ms
 Test Files  1 failed (1)
      Tests  1 failed | 19 skipped (20)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/components/SourcesManager/erasurePanels.moved.test.tsx > ErasurePanel once moved > sends an email as the deployment and an author in the current workspace
AssertionError: expected [ 'deployment', 'deployment' ] to strictly equal [ 'deployment', 'workspace' ]
- Expected
+ Received
-   "workspace",
+   "deployment",
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx:274:55
 ❯ runWithExpensiveErrorDiagnosticsDisabled node_modules/@testing-library/dom/dist/config.js:47:12
 ❯ checkCallback node_modules/@testing-library/dom/dist/wait-for.js:124:77
 ❯ Timeout.checkRealTimersCallback node_modules/@testing-library/dom/dist/wait-for.js:118:16
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > ErasurePanel once moved > sends an email as the deployment and an author in the current workspace 493ms
 Test Files  1 passed (1)
      Tests  1 passed | 19 skipped (20)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > ErasurePanel once moved > sends an email as the deployment and an author in the current workspace 526ms
 Test Files  1 passed (1)
      Tests  1 passed | 19 skipped (20)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > ErasurePanel once moved > sends an email as the deployment and an author in the current workspace 492ms
 Test Files  1 passed (1)
      Tests  1 passed | 19 skipped (20)
```

## Reasons

- **Tests the item.** Sends an email as the deployment and an author in the current workspace.
- **Real path.** A realistic hard-coding that would widen an author erasure from the current workspace to the whole deployment.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (once moved, the start passes 'email' instead of the chosen field, so every erasure (author, source id, CSV row) goes deployment-wide), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 on voc-lead's carry at 83655e7cd (7.606.00, (e4) with its review follow-up). The break is the product break this test was pre-judged on in (e4)'s commit 1 or 2 (GO), placed in today's file.
- **Refitted** by voc-eval2/1 at 1745a8fdfcb99795c833856f5bb036d979acc1d7: the Break above is the earlier one's rule on the code as 7.613.00 left it (the start passes 'email' instead of the chosen field; the line now takes the move read again (7.613.00's stale tab)); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree 091c182f at 1745a8fdfcb99795c833856f5bb036d979acc1d7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
