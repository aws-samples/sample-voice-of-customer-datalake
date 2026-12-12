---
item: 7.569.00
test: voc-datalake/frontend/src/pages/FeatureRequests/FeatureBoard.test.tsx::promoting a request to a project > in a workspace that still shares the deployment's people (3h-S12a-1: even with its projects split) > once the deployment has moved into default, says Promote isn't open in a workspace, never to go to default
digest: afd311b9c43180891d8432246cf4eef870c017cff580903a2a7e3659921d942d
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/FeatureRequests/FeatureBoard.test.tsx -t '^promoting a request to a project > in a workspace that still shares the deployment'"'"'s people \(3h-S12a-1: even with its projects split\) > once the deployment has moved into default, says Promote isn'"'"'t open in a workspace, never to go to default$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to 76fb3cb56 (the `tree` above), nothing overlaid, recorded at 76fb3cb56.

## Break

After the move a shared workspace's Promote note still gives the shared stores' refusal, now 'do this in the default workspace', instead of saying Promote isn't open in a workspace.

```diff
diff --git a/voc-datalake/frontend/src/pages/FeatureRequests/PromotePanel.tsx b/voc-datalake/frontend/src/pages/FeatureRequests/PromotePanel.tsx
--- a/voc-datalake/frontend/src/pages/FeatureRequests/PromotePanel.tsx
+++ b/voc-datalake/frontend/src/pages/FeatureRequests/PromotePanel.tsx
@@ -66,7 +66,7 @@
   const shared = useDeploymentShared()
   const sharedText = useSharedRefusalText()
   const moved = useDeploymentMoved()
-  if (shared && !moved) return sharedText
+  if (shared) return sharedText // voc-eval break
   return inWorkspace ? t('promote.notInWorkspace') : null
 }
 
```

## Red

```
       × once the deployment has moved into default, says Promote isn't open in a workspace, never to go to default 199ms
 Test Files  1 failed (1)
      Tests  1 failed | 27 skipped (28)
 FAIL  src/pages/FeatureRequests/FeatureBoard.test.tsx > promoting a request to a project > in a workspace that still shares the deployment's people (3h-S12a-1: even with its projects split) > once the deployment has moved into default, says Promote isn't open in a workspace, never to go to default
Error: expect(element).toHaveTextContent()
Expected element to have text content:
Received:
 ❯ expectPromoteOffUpFront src/pages/FeatureRequests/FeatureBoard.test.tsx:60:42
 ❯ src/pages/FeatureRequests/FeatureBoard.test.tsx:344:9
```

The failure is the test's own expectation, shown above.

## Green

After `PromotePanel.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/FeatureRequests/FeatureBoard.test.tsx > promoting a request to a project > in a workspace that still shares the deployment's people (3h-S12a-1: even with its projects split) > once the deployment has moved into default, says Promote isn't open in a workspace, never to go to default 272ms
 Test Files  1 passed (1)
      Tests  1 passed | 27 skipped (28)
```

```
 ✓ src/pages/FeatureRequests/FeatureBoard.test.tsx > promoting a request to a project > in a workspace that still shares the deployment's people (3h-S12a-1: even with its projects split) > once the deployment has moved into default, says Promote isn't open in a workspace, never to go to default 343ms
 Test Files  1 passed (1)
      Tests  1 passed | 27 skipped (28)
```

```
 ✓ src/pages/FeatureRequests/FeatureBoard.test.tsx > promoting a request to a project > in a workspace that still shares the deployment's people (3h-S12a-1: even with its projects split) > once the deployment has moved into default, says Promote isn't open in a workspace, never to go to default 835ms
 Test Files  1 passed (1)
      Tests  1 passed | 27 skipped (28)
```

## Reasons

- **Tests the item.** In a workspace that still shares the deployment's people (3h-S12a-1: even with its projects split) > once the deployment has moved into default, says Promote isn't open in a workspace, never to go to default.
- **Real path.** The real board page, PromotePanel and the shared-refusal hooks render; the board API, projectsApi and workspacesApi.current are stand-ins.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (after the move a shared workspace's Promote note still gives the shared stores' refusal, now 'do this in the default workspace', instead of saying Promote isn't open in a workspace), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
