---
item: 7.569.00
test: voc-datalake/frontend/src/pages/WorkspaceSettings/WorkspaceSettings.test.tsx::WorkspaceSettings: the workspace's categories, dimensions and source policies > keeps the workspace's own editors once the deployment has moved: the page Administration's notice links to
digest: b87f6a0ab795e19cba7fbaf1880170e5c50e9fd5bb08b530b0195a0b8e1ad3dd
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/WorkspaceSettings/WorkspaceSettings.test.tsx -t '^WorkspaceSettings: the workspace'"'"'s categories, dimensions and source policies > keeps the workspace'"'"'s own editors once the deployment has moved: the page Administration'"'"'s notice links to$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to 76fb3cb56 (the `tree` above), nothing overlaid, recorded at 76fb3cb56.

## Break

The workspace's own Categories card is wrapped like Administration's Deployment-scope one, so after the move it shows the moved notice (linking back to this very page) instead of the editor.

```diff
diff --git a/voc-datalake/frontend/src/pages/WorkspaceSettings/WorkspaceSettings.tsx b/voc-datalake/frontend/src/pages/WorkspaceSettings/WorkspaceSettings.tsx
--- a/voc-datalake/frontend/src/pages/WorkspaceSettings/WorkspaceSettings.tsx
+++ b/voc-datalake/frontend/src/pages/WorkspaceSettings/WorkspaceSettings.tsx
@@ -32,7 +32,9 @@
 import { Info, Layers, ShieldCheck, Tags } from 'lucide-react'
 import type { LucideIcon } from 'lucide-react'
 import type { ReactNode } from 'react'
-import CategoriesManager from '../../components/CategoriesManager/CategoriesManager'
+import CategoriesEditor from '../../components/CategoriesManager/CategoriesManager'
+import { DeploymentScoped } from '../../workspace/MovedToDefaultNotice'
+const CategoriesManager = () => <DeploymentScoped to="/workspace-settings"><CategoriesEditor /></DeploymentScoped> // voc-eval break
 import DimensionsManager from '../../components/DimensionsManager/DimensionsManager'
 import Notice from '../../components/Notice/Notice'
 import SourcesManager from '../../components/SourcesManager/SourcesManager'
```

## Red

```
     × keeps the workspace's own editors once the deployment has moved: the page Administration's notice links to 161ms
 Test Files  1 failed (1)
      Tests  1 failed | 21 skipped (22)
 FAIL  src/pages/WorkspaceSettings/WorkspaceSettings.test.tsx > WorkspaceSettings: the workspace's categories, dimensions and source policies > keeps the workspace's own editors once the deployment has moved: the page Administration's notice links to
AssertionError: expected [ <section …(2)>…(2)</section>, …(1) ] to strictly equal [ Anything, null ]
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

The failure is the test's own expectation, shown above.

## Green

After `WorkspaceSettings.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/WorkspaceSettings/WorkspaceSettings.test.tsx > WorkspaceSettings: the workspace's categories, dimensions and source policies > keeps the workspace's own editors once the deployment has moved: the page Administration's notice links to 135ms
 Test Files  1 passed (1)
      Tests  1 passed | 21 skipped (22)
```

```
 ✓ src/pages/WorkspaceSettings/WorkspaceSettings.test.tsx > WorkspaceSettings: the workspace's categories, dimensions and source policies > keeps the workspace's own editors once the deployment has moved: the page Administration's notice links to 148ms
 Test Files  1 passed (1)
      Tests  1 passed | 21 skipped (22)
```

```
 ✓ src/pages/WorkspaceSettings/WorkspaceSettings.test.tsx > WorkspaceSettings: the workspace's categories, dimensions and source policies > keeps the workspace's own editors once the deployment has moved: the page Administration's notice links to 135ms
 Test Files  1 passed (1)
      Tests  1 passed | 21 skipped (22)
```

## Reasons

- **Tests the item.** Keeps the workspace's own editors once the deployment has moved: the page Administration's notice links to.
- **Real path.** The real WorkspaceSettings page, its editors and MovedToDefaultNotice render with a real QueryClient; the API client is the routed fetchApi double.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the workspace's own Categories card is wrapped like Administration's Deployment-scope one, so after the move it shows the moved notice (linking back to this very page) instead of the editor), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
