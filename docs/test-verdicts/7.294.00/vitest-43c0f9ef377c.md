---
item: 7.294.00
test: voc-datalake/frontend/src/pages/FeatureRequests/FeatureBoard.test.tsx::promoting a request to a project > in a workspace that still shares the deployment's people (3h-S12a-1: even with its projects split) > says why up front and keeps Promote off, so no project is made for a Promote the server refuses
digest: 6d51ce1f0393ee93e514871949ce62c7521fbe38e2a85735649cddab9c936b08
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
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

3h-S12a-1, the projects' switch: -c workspacesNative=true turns the projects seam on for a deployment, off by default; a project route not per workspace yet answers a 409 that says so instead of a 50…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/FeatureRequests/FeatureBoard.test.tsx -t '^promoting a request to a project > in a workspace that still shares the deployment'"'"'s people \(3h-S12a-1: even with its projects split\) > says why up front and keeps Promote off, so no project is made for a Promote the server refuses$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to 76fb3cb56 (the `tree` above), nothing overlaid, recorded at 76fb3cb56.

## Break

Promote stays on in a workspace that still shares the deployment's people. (the earlier verdict's own changed lines, refitted: only their context moved)

```diff
diff --git a/voc-datalake/frontend/src/pages/FeatureRequests/PromotePanel.tsx b/voc-datalake/frontend/src/pages/FeatureRequests/PromotePanel.tsx
--- a/voc-datalake/frontend/src/pages/FeatureRequests/PromotePanel.tsx
+++ b/voc-datalake/frontend/src/pages/FeatureRequests/PromotePanel.tsx
@@ -91,7 +91,7 @@
   const inWorkspace = useCurrentWorkspace() !== null
   const refused = useSharedStoreWriteRefused() || inWorkspace
   const note = usePromoteNote(inWorkspace)
-  const ready = !refused && choice !== '' && (choice !== NEW_PROJECT || newName.trim() !== '')
+  const ready = choice !== '' && (choice !== NEW_PROJECT || newName.trim() !== '')
   return (
     <section className="card p-3 space-y-3" aria-label={t('promote.title')}>
       <h3 className="text-sm font-medium text-text">{t('promote.title')}</h3>
```

## Red

```
       × says why up front and keeps Promote off, so no project is made for a Promote the server refuses 225ms
 Test Files  1 failed (1)
      Tests  1 failed | 27 skipped (28)
 FAIL  src/pages/FeatureRequests/FeatureBoard.test.tsx > promoting a request to a project > in a workspace that still shares the deployment's people (3h-S12a-1: even with its projects split) > says why up front and keeps Promote off, so no project is made for a Promote the server refuses
Error: expect(element).toBeDisabled()
Received element is not disabled:
 ❯ expectPromoteOffUpFront src/pages/FeatureRequests/FeatureBoard.test.tsx:63:58
 ❯ src/pages/FeatureRequests/FeatureBoard.test.tsx:335:7
```

## Green

After the file was copied back and compared byte-identical:

```
✓ src/pages/FeatureRequests/FeatureBoard.test.tsx > promoting a request to a project > in a workspace that still shares the deployment's people (3h-S12a-1: even with its projects split) > says why up front and keeps Promote off, so no project is made for a Promote the server refuses 227ms
 Test Files  1 passed (1)
      Tests  1 passed | 27 skipped (28)
```

```
✓ src/pages/FeatureRequests/FeatureBoard.test.tsx > promoting a request to a project > in a workspace that still shares the deployment's people (3h-S12a-1: even with its projects split) > says why up front and keeps Promote off, so no project is made for a Promote the server refuses 223ms
 Test Files  1 passed (1)
      Tests  1 passed | 27 skipped (28)
```

```
✓ src/pages/FeatureRequests/FeatureBoard.test.tsx > promoting a request to a project > in a workspace that still shares the deployment's people (3h-S12a-1: even with its projects split) > says why up front and keeps Promote off, so no project is made for a Promote the server refuses 227ms
 Test Files  1 passed (1)
      Tests  1 passed | 27 skipped (28)
```

## Reasons

- **Tests the item.** In a workspace that still shares the deployment's people (3h-S12a-1: even with its projects split) > says why up front and keeps Promote off, so no project is made for a Promote the server refuses.
- **Real path.** The real board page and its Promote panel (`PromotePanel.tsx`, `workspace/sharedUntilSwitched.ts`) rendered with the suite's fake board API and the current workspace's server answer stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (promote stays on in a workspace that still shares the deployment's people. (the earlier verdict's own changed lines, refitted: only their context moved)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/248 on voc-lead's train 55 (at b9d92a780): 7.573.00 (the Users item) edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
