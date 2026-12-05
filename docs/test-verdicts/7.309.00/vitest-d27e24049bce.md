---
item: 7.309.00
test: voc-datalake/frontend/src/workspace/WorkspaceGate.firstRun.test.tsx::a 409 workspace_required outside a workspace > says the caller's workspaces could not be loaded, not that a workspace cannot open, when their list failed too
digest: 605ef8016a3bd9c2b3dcbb7a24e310489c6a7bf1c264f7a9250988880600108c
verdict: ACCEPT
evaluator: voc-eval/227
author: voc-mp-e/author
sha: 1af767042
tree: 18d7918d38b858299ac6e158f9285b1c31f65f2b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-S12a-2b, the web app's first run on a deployment born on workspaces: `GET /me/workspaces` says a workspace is required with the switch on, and outside a workspace the app then shows the picker or the first run, never a page without a workspace: a platform admin chooses one of the deployment's workspaces or creates the first, anyone else is told to ask to be invited; a 409 `workspace_required` says the same.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/workspace/WorkspaceGate.firstRun.test.tsx -t '^a 409 workspace_required outside a workspace > says the caller'"'"'s workspaces could not be loaded, not that a workspace cannot open, when their list failed too$'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), with vitest. The author's tree was not edited. Recorded at 1af767042, the carry's HEAD.

## Break

Outside a workspace the unavailable page says a workspace cannot open, not that the caller's workspaces could not be loaded.

```diff
diff --git a/voc-datalake/frontend/src/workspace/WorkspaceChoice.tsx b/voc-datalake/frontend/src/workspace/WorkspaceChoice.tsx
--- a/voc-datalake/frontend/src/workspace/WorkspaceChoice.tsx
+++ b/voc-datalake/frontend/src/workspace/WorkspaceChoice.tsx
@@ -221,7 +221,7 @@
   return (
     <GatePage
       title={t('workspaces.unavailable.title')}
-      body={outside ? t('workspaces.unavailable.outsideBody') : t('workspaces.unavailable.body')}
+      body={t('workspaces.unavailable.body')}
       actions={(
         <button type="button" className="btn btn-primary gap-2" onClick={() => onRetry()} disabled={retrying}>
           <RotateCw size={16} className={clsx(retrying && 'animate-spin')} aria-hidden="true" />
```

## Red

```
     × says the caller's workspaces could not be loaded, not that a workspace cannot open, when their list failed too 5025ms
 Test Files  1 failed (1)
      Tests  1 failed | 10 skipped (11)
 FAIL  src/workspace/WorkspaceGate.firstRun.test.tsx > a 409 workspace_required outside a workspace > says the caller's workspaces could not be loaded, not that a workspace cannot open, when their list failed too
TestingLibraryElementError: Unable to find an element with the text: Your workspaces could not be loaded. Try again.. This could be because the text is broken up by multiple elements. In this case, you can provide a function for your text matcher to make your matcher more flexible.
 ❯ waitForWrapper node_modules/@testing-library/dom/dist/wait-for.js:163:27
 ❯ src/workspace/WorkspaceGate.firstRun.test.tsx:188:25
```

The failure is the test's own expectation, shown above.

## Green

After `WorkspaceChoice.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/workspace/WorkspaceGate.firstRun.test.tsx > a 409 workspace_required outside a workspace > says the caller's workspaces could not be loaded, not that a workspace cannot open, when their list failed too 45ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

```
 ✓ src/workspace/WorkspaceGate.firstRun.test.tsx > a 409 workspace_required outside a workspace > says the caller's workspaces could not be loaded, not that a workspace cannot open, when their list failed too 43ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

```
 ✓ src/workspace/WorkspaceGate.firstRun.test.tsx > a 409 workspace_required outside a workspace > says the caller's workspaces could not be loaded, not that a workspace cannot open, when their list failed too 46ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

## Reasons

- **Tests the item.** Says the caller's workspaces could not be loaded, not that a workspace cannot open, when their list failed too.
- **Real path.** The real workspace gate and its pages (`WorkspaceGate.tsx`, `WorkspaceChoice.tsx`, `gateDecision.ts`) rendered over the suite's API stubs; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (outside a workspace the unavailable page says a workspace cannot open, not that the caller's workspaces could not be loaded), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
