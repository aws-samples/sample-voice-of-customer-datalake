---
item: 7.606.00
test: voc-datalake/frontend/src/components/SourcesManager/erasurePanels.moved.test.tsx::ErasurePanel once moved > sends an email as the deployment and an author in the current workspace
digest: 64ec3e3a1ddc6faf3bf9da023700c04f656ed2d477ab4c743635a199bd371fb9
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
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
diff --git a/voc-datalake/frontend/src/components/SourcesManager/ErasurePanel.tsx b/voc-datalake/frontend/src/components/SourcesManager/ErasurePanel.tsx
--- a/voc-datalake/frontend/src/components/SourcesManager/ErasurePanel.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/ErasurePanel.tsx
@@ -148,7 +148,7 @@
   const confirmMessage = useConfirmMessage(field, source)
   const start = useStartErasure(() => sourceProfilesApi.startErasure({
     field, value: value.trim(), source, legal_basis: legalBasis.trim(),
-  }, personErasureScope(field, moved)), {
+  }, personErasureScope('email', moved)), {  // voc-eval break
     onAccepted: () => {
       setValue('')
       setLegalBasis('')
```

## Red

```
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx (11 tests | 1 failed | 10 skipped) 5484ms
   ❯ ErasurePanel once moved (3)
     × sends an email as the deployment and an author in the current workspace 5482ms
 Test Files  1 failed (1)
      Tests  1 failed | 10 skipped (11)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/components/SourcesManager/erasurePanels.moved.test.tsx > ErasurePanel once moved > sends an email as the deployment and an author in the current workspace
AssertionError: expected [ 'deployment', 'deployment' ] to strictly equal [ 'deployment', 'workspace' ]
- Expected
+ Received
-   "workspace",
+   "deployment",
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx:224:55
 ❯ runWithExpensiveErrorDiagnosticsDisabled node_modules/@testing-library/dom/dist/config.js:47:12
 ❯ checkCallback node_modules/@testing-library/dom/dist/wait-for.js:124:77
 ❯ Timeout.checkRealTimersCallback node_modules/@testing-library/dom/dist/wait-for.js:118:16
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > ErasurePanel once moved > sends an email as the deployment and an author in the current workspace 481ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > ErasurePanel once moved > sends an email as the deployment and an author in the current workspace 475ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > ErasurePanel once moved > sends an email as the deployment and an author in the current workspace 488ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

## Reasons

- **Tests the item.** Sends an email as the deployment and an author in the current workspace.
- **Real path.** A realistic hard-coding that would widen an author erasure from the current workspace to the whole deployment.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (once moved, the start passes 'email' instead of the chosen field, so every erasure (author, source id, CSV row) goes deployment-wide), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 on voc-lead's carry at 83655e7cd (7.606.00, (e4) with its review follow-up). The break is the product break this test was pre-judged on in (e4)'s commit 1 or 2 (GO), placed in today's file.
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 22:48 split of 7.610.00's records.
