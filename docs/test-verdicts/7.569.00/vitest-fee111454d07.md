---
item: 7.569.00
test: voc-datalake/frontend/src/pages/FeatureRequests/FeatureBoard.test.tsx::promoting a request to a project > in a workspace that still shares the deployment's people (3h-S12a-1: even with its projects split) > once the deployment has moved into default, says Promote isn't open in a workspace, never to go to default
digest: 6d51ce1f0393ee93e514871949ce62c7521fbe38e2a85735649cddab9c936b08
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: b9d92a780
tree: ed61c83016b772862198cd7fb51afa997b4d374f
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

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to b9d92a780 (the `tree` above), nothing overlaid, recorded at b9d92a780.

## Break

After the move a shared workspace's Promote note still gives the shared stores' refusal instead of saying Promote isn't open there (the earlier verdict's own changed line, refitted: 7.573.00 changed the line after it).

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
   if (!inWorkspace) return null
   // Once moved, the server's REQUESTS_MOVED_MESSAGE: Promote isn't open in a workspace yet (the deployment's requests
   // are default's then, so "it reads only the deployment's board requests" would point nowhere).
```

## Red

```
       × once the deployment has moved into default, says Promote isn't open in a workspace, never to go to default 150ms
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
 ✓ src/pages/FeatureRequests/FeatureBoard.test.tsx > promoting a request to a project > in a workspace that still shares the deployment's people (3h-S12a-1: even with its projects split) > once the deployment has moved into default, says Promote isn't open in a workspace, never to go to default 220ms
 Test Files  1 passed (1)
      Tests  1 passed | 27 skipped (28)
```

```
 ✓ src/pages/FeatureRequests/FeatureBoard.test.tsx > promoting a request to a project > in a workspace that still shares the deployment's people (3h-S12a-1: even with its projects split) > once the deployment has moved into default, says Promote isn't open in a workspace, never to go to default 221ms
 Test Files  1 passed (1)
      Tests  1 passed | 27 skipped (28)
```

```
 ✓ src/pages/FeatureRequests/FeatureBoard.test.tsx > promoting a request to a project > in a workspace that still shares the deployment's people (3h-S12a-1: even with its projects split) > once the deployment has moved into default, says Promote isn't open in a workspace, never to go to default 223ms
 Test Files  1 passed (1)
      Tests  1 passed | 27 skipped (28)
```

## Reasons

- **Tests the item.** In a workspace that still shares the deployment's people (3h-S12a-1: even with its projects split) > once the deployment has moved into default, says Promote isn't open in a workspace, never to go to default.
- **Real path.** The real FeatureBoard and its PromotePanel render; only the API (the network edge) is a stand-in.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (after the move a shared workspace's Promote note still gives the shared stores' refusal instead of saying Promote isn't open there (the earlier verdict's own changed line, refitted: 7.573.00 changed the line after it)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
