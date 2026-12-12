---
item: 7.569.00
test: voc-datalake/frontend/src/workspace/WorkspaceGate.test.tsx::WorkspaceGate once the deployment has moved into default (the route split, slice E) > tells a caller in no workspace so, with sign-out, never the app outside one
digest: adbf667960d20ce5932eab14394921f010dd80b4942360a5167a33f0ab35f8c4
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 76fb3cb56
tree: b9d891bcfc2265b575212a062d3686630a6b1c9c
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's slice E, the web app (docs/multi-workspace.md (e4), "E, owed").

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/workspace/WorkspaceGate.test.tsx -t '^WorkspaceGate once the deployment has moved into default \(the route split, slice E\) > tells a caller in no workspace so, with sign-out, never the app outside one$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to 76fb3cb56 (the `tree` above), nothing overlaid, recorded at 76fb3cb56.

## Break

The first run (no workspace where one is required) is shown with the app rendered beneath it.

```diff
diff --git a/voc-datalake/frontend/src/workspace/WorkspaceGate.tsx b/voc-datalake/frontend/src/workspace/WorkspaceGate.tsx
--- a/voc-datalake/frontend/src/workspace/WorkspaceGate.tsx
+++ b/voc-datalake/frontend/src/workspace/WorkspaceGate.tsx
@@ -259,7 +259,7 @@
   if (decision === null || decision.kind === 'redirect') return <PageLoader />
   if (decision.kind === 'unavailable') return <WorkspaceUnavailable onRetry={retry} retrying={retrying} outside={decision.outside === true} />
   const outside = outsidePage(decision)
-  if (outside !== null) return outside
+  if (outside !== null) return decision.kind === 'first-run' ? <>{outside}{open}</> : outside // voc-eval break
   if (decision.kind === 'not-found' || server.refusedId !== null || server.unlistedRefused) {
     return <NotFoundPage workspaces={workspaces} refusedId={server.refusedId} />
   }
```

## Red

```
     × tells a caller in no workspace so, with sign-out, never the app outside one 119ms
 Test Files  1 failed (1)
      Tests  1 failed | 31 skipped (32)
 FAIL  src/workspace/WorkspaceGate.test.tsx > WorkspaceGate once the deployment has moved into default (the route split, slice E) > tells a caller in no workspace so, with sign-out, never the app outside one
AssertionError: expected [ <p></p>, <button …(2)>…(1)</button> ] to strictly equal [ null, Anything ]
- Expected
+ Received
-   null,
+   <p>
+     App page in 
+     no workspace
+   </p>,
 ❯ src/workspace/WorkspaceGate.test.tsx:176:8
```

The failure is the test's own expectation, shown above.

## Green

After `WorkspaceGate.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/workspace/WorkspaceGate.test.tsx > WorkspaceGate once the deployment has moved into default (the route split, slice E) > tells a caller in no workspace so, with sign-out, never the app outside one 119ms
 Test Files  1 passed (1)
      Tests  1 passed | 31 skipped (32)
```

```
 ✓ src/workspace/WorkspaceGate.test.tsx > WorkspaceGate once the deployment has moved into default (the route split, slice E) > tells a caller in no workspace so, with sign-out, never the app outside one 112ms
 Test Files  1 passed (1)
      Tests  1 passed | 31 skipped (32)
```

```
 ✓ src/workspace/WorkspaceGate.test.tsx > WorkspaceGate once the deployment has moved into default (the route split, slice E) > tells a caller in no workspace so, with sign-out, never the app outside one 108ms
 Test Files  1 passed (1)
      Tests  1 passed | 31 skipped (32)
```

## Reasons

- **Tests the item.** Tells a caller in no workspace so, with sign-out, never the app outside one.
- **Real path.** The real WorkspaceGate, FirstWorkspace and workspacesApi run on a real QueryClient; the API is the routed fetchApi double and the app a stand-in page.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the first run (no workspace where one is required) is shown with the app rendered beneath it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
