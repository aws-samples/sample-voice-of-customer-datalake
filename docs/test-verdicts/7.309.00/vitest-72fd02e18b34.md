---
item: 7.309.00
test: voc-datalake/frontend/src/workspace/WorkspaceGate.firstRun.test.tsx::the first run where GET /me/workspaces says a workspace is required > says a workspace refused in this tab is not available, never that the caller belongs to none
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/workspace/WorkspaceGate.firstRun.test.tsx -t '^the first run where GET \/me\/workspaces says a workspace is required > says a workspace refused in this tab is not available, never that the caller belongs to none$'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), with vitest. The author's tree was not edited. Recorded at 1af767042, the carry's HEAD.

## Break

A workspace refused in this tab is not seen: the first run says the caller belongs to none.

```diff
diff --git a/voc-datalake/frontend/src/workspace/WorkspaceGate.tsx b/voc-datalake/frontend/src/workspace/WorkspaceGate.tsx
--- a/voc-datalake/frontend/src/workspace/WorkspaceGate.tsx
+++ b/voc-datalake/frontend/src/workspace/WorkspaceGate.tsx
@@ -246,7 +246,7 @@
   if (decision.kind !== 'first-run') return null
   // Their workspaces were refused in this tab (being deleted, or a membership just removed): say that one is not
   // available, as without the switch, never that they belong to none.
-  return refusedWorkspaceIds().length > 0
+  return refusedWorkspaceIds().length < 0
     ? <WorkspaceChoice workspaces={[]} path="/" notFound refused />
     : <FirstWorkspace />
 }
```

## Red

```
     × says a workspace refused in this tab is not available, never that the caller belongs to none 5022ms
 Test Files  1 failed (1)
      Tests  1 failed | 10 skipped (11)
 FAIL  src/workspace/WorkspaceGate.firstRun.test.tsx > the first run where GET /me/workspaces says a workspace is required > says a workspace refused in this tab is not available, never that the caller belongs to none
TestingLibraryElementError: Unable to find an element with the text: This workspace is not available.. This could be because the text is broken up by multiple elements. In this case, you can provide a function for your text matcher to make your matcher more flexible.
 ❯ waitForWrapper node_modules/@testing-library/dom/dist/wait-for.js:163:27
 ❯ src/workspace/WorkspaceGate.firstRun.test.tsx:162:25
```

The failure is the test's own expectation, shown above.

## Green

After `WorkspaceGate.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/workspace/WorkspaceGate.firstRun.test.tsx > the first run where GET /me/workspaces says a workspace is required > says a workspace refused in this tab is not available, never that the caller belongs to none 87ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

```
 ✓ src/workspace/WorkspaceGate.firstRun.test.tsx > the first run where GET /me/workspaces says a workspace is required > says a workspace refused in this tab is not available, never that the caller belongs to none 91ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

```
 ✓ src/workspace/WorkspaceGate.firstRun.test.tsx > the first run where GET /me/workspaces says a workspace is required > says a workspace refused in this tab is not available, never that the caller belongs to none 88ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

## Reasons

- **Tests the item.** Says a workspace refused in this tab is not available, never that the caller belongs to none.
- **Real path.** The real workspace gate and its pages (`WorkspaceGate.tsx`, `WorkspaceChoice.tsx`, `gateDecision.ts`) rendered over the suite's API stubs; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a workspace refused in this tab is not seen: the first run says the caller belongs to none), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
