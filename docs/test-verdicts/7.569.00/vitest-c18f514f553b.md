---
item: 7.569.00
test: voc-datalake/frontend/src/pages/Settings/movedDeploymentEditors.test.tsx::once the deployment has moved into default, Administration's moved editors say where they went > Categories
digest: 47aad18f71462ae2a9e8f141b8de860bf7bee0e66ece28696e3b72a61f167fbc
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Settings/movedDeploymentEditors.test.tsx -t '^once the deployment has moved into default, Administration'"'"'s moved editors say where they went > Categories$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to b9d92a780 (the `tree` above), nothing overlaid, recorded at b9d92a780.

## Break

Categories' moved notice links to default's /settings instead of its workspace settings, where the categories went. (a break of this case's own row)

```diff
diff --git a/voc-datalake/frontend/src/pages/Settings/SettingsSections.tsx b/voc-datalake/frontend/src/pages/Settings/SettingsSections.tsx
--- a/voc-datalake/frontend/src/pages/Settings/SettingsSections.tsx
+++ b/voc-datalake/frontend/src/pages/Settings/SettingsSections.tsx
@@ -188,7 +188,7 @@
         <>
           {/* The deployment's categories from any address (inside a workspace the notice says so); once the
               deployment has moved into default, default's (the route split): the notice says where. */}
-          <DeploymentScoped to="/workspace-settings">
+          <DeploymentScoped to="/settings">
             <WorkspaceConfigNotice />
             <ConfigScopeContext.Provider value="deployment"><CategoriesManager /></ConfigScopeContext.Provider>
           </DeploymentScoped>
```

## Red

```
     × Categories 110ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
 FAIL  src/pages/Settings/movedDeploymentEditors.test.tsx > once the deployment has moved into default, Administration's moved editors say where they went > Categories
Error: expect(element).toHaveAttribute("href", "/workspace/default/workspace-settings") // element.getAttribute("href") === "/workspace/default/workspace-settings"
Expected the element to have attribute:
Received:
 ❯ src/pages/Settings/movedDeploymentEditors.test.tsx:30:86
```

The failure is the test's own expectation, shown above.

## Green

After `SettingsSections.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/Settings/movedDeploymentEditors.test.tsx > once the deployment has moved into default, Administration's moved editors say where they went > Categories 112ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/pages/Settings/movedDeploymentEditors.test.tsx > once the deployment has moved into default, Administration's moved editors say where they went > Categories 116ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/pages/Settings/movedDeploymentEditors.test.tsx > once the deployment has moved into default, Administration's moved editors say where they went > Categories 107ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **Tests the item.** Categories.
- **Real path.** Renders the real CategoriesSection with the real DeploymentScoped/MovedToDefaultNotice and workspaceUrl under a test router; the moved flag is set through the real setDeploymentMoved.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (categories' moved notice links to default's /settings instead of its workspace settings, where the categories went. (a break of this case's own row)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
