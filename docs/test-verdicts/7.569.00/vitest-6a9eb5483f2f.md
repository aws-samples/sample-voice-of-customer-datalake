---
item: 7.569.00
test: voc-datalake/frontend/src/pages/Settings/DataSourcesPage.test.tsx::this workspace's sources (the page's default) > says nothing of the move to a platform administrator who did not ask for the Deployment scope
digest: 525a744c6772576dc44d83a8e0ddfb5f373170a64a059f7c05738b90c7408975
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 25bdf7c73
tree: 028bb3d35e3f3f2d2a8644151d8770bffa8e46ae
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Settings/DataSourcesPage.test.tsx -t '^this workspace'"'"'s sources \(the page'"'"'s default\) > says nothing of the move to a platform administrator who did not ask for the Deployment scope$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to 76fb3cb56 (the `tree` above), nothing overlaid, recorded at 76fb3cb56.

## Break

Every platform administrator gets the moved notice once the deployment has moved, whether or not they asked for the Deployment scope.

```diff
diff --git a/voc-datalake/frontend/src/pages/Settings/DataSourcesPage.tsx b/voc-datalake/frontend/src/pages/Settings/DataSourcesPage.tsx
--- a/voc-datalake/frontend/src/pages/Settings/DataSourcesPage.tsx
+++ b/voc-datalake/frontend/src/pages/Settings/DataSourcesPage.tsx
@@ -91,7 +91,7 @@
   const moved = useDeploymentMoved()
   const mayUseDeployment = platformAdministrator && !moved
   const scope: SourceScope = requested === 'deployment' && mayUseDeployment ? 'deployment' : 'workspace'
-  const askedAfterTheMove = moved && platformAdministrator && requested === 'deployment'
+  const askedAfterTheMove = moved && platformAdministrator // voc-eval break
   return { scope, setScope, mayUseDeployment, askedAfterTheMove }
 }
 
```

## Red

```
     × says nothing of the move to a platform administrator who did not ask for the Deployment scope 66ms
 Test Files  1 failed (1)
      Tests  1 failed | 13 skipped (14)
 FAIL  src/pages/Settings/DataSourcesPage.test.tsx > this workspace's sources (the page's default) > says nothing of the move to a platform administrator who did not ask for the Deployment scope
AssertionError: expected [ null, …(1) ] to strictly equal [ null, null ]
- Expected
+ Received
-   null,
+   <div
+     class="space-y-2"
+     data-testid="moved-to-default"
+   >
+     <div
+       class="flex flex-col gap-3 rounded-lg border p-3 text-sm sm:flex-row sm:items-center border-warn/30 bg-warn-subtle text-text"
+       role="note"
+     >
+       <span
+         class="flex flex-1 items-center gap-2"
+       >
+         <svg
+           aria-hidden="true"
+           class="lucide lucide-info flex-shrink-0 text-warn"
+           fill="none"
+           height="16"
+           stroke="currentColor"
+           stroke-linecap="round"
+           stroke-linejoin="round"
+           stroke-width="2"
+           viewBox="0 0 24 24"
+           width="16"
+           xmlns="http://www.w3.org/2000/svg"
+         >
+           <circle
+             cx="12"
+             cy="12"
+             r="10"
+           />
+           <path
+             d="M12 16v-4"
```

## Green

After the file was copied back and compared byte-identical:

```
✓ src/pages/Settings/DataSourcesPage.test.tsx > this workspace's sources (the page's default) > says nothing of the move to a platform administrator who did not ask for the Deployment scope 58ms
 Test Files  1 passed (1)
      Tests  1 passed | 13 skipped (14)
```

```
✓ src/pages/Settings/DataSourcesPage.test.tsx > this workspace's sources (the page's default) > says nothing of the move to a platform administrator who did not ask for the Deployment scope 60ms
 Test Files  1 passed (1)
      Tests  1 passed | 13 skipped (14)
```

```
✓ src/pages/Settings/DataSourcesPage.test.tsx > this workspace's sources (the page's default) > says nothing of the move to a platform administrator who did not ask for the Deployment scope 59ms
 Test Files  1 passed (1)
      Tests  1 passed | 13 skipped (14)
```

## Reasons

- **Tests the item.** Says nothing of the move to a platform administrator who did not ask for the Deployment scope.
- **Real path.** The real DataSourcesPage and MovedToDefaultNotice render; fetch, the config store, runtime config, auth and the plugin list are stand-ins.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (every platform administrator gets the moved notice once the deployment has moved, whether or not they asked for the Deployment scope), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/248 on voc-lead's train 54 (at 25bdf7c73): 7.570.00 (the Sources item) edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
