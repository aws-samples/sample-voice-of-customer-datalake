---
item: 7.569.00
test: voc-datalake/frontend/src/pages/Settings/DataSourcesPage.test.tsx::this workspace's sources (the page's default) > once the deployment has moved into default, offers no Deployment scope and shows the workspace's, ?scope=deployment too
digest: 707b3a8d2d3d5237d72bf128735eb8f7691b982689b1a7534500c951888c4ffe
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Settings/DataSourcesPage.test.tsx -t '^this workspace'"'"'s sources \(the page'"'"'s default\) > once the deployment has moved into default, offers no Deployment scope and shows the workspace'"'"'s, \?scope=deployment too$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to 76fb3cb56 (the `tree` above), nothing overlaid, recorded at 76fb3cb56.

## Break

The notice for a Deployment scope asked for after the move links to default's Sources section instead of its Source settings page.

```diff
diff --git a/voc-datalake/frontend/src/pages/Settings/DataSourcesPage.tsx b/voc-datalake/frontend/src/pages/Settings/DataSourcesPage.tsx
--- a/voc-datalake/frontend/src/pages/Settings/DataSourcesPage.tsx
+++ b/voc-datalake/frontend/src/pages/Settings/DataSourcesPage.tsx
@@ -103,7 +103,7 @@
   const deploymentShown = scope === 'deployment' || workspace === null
   return (
     <>
-      {askedAfterTheMove ? <MovedToDefaultNotice path="/admin/sources/plugins" /> : null}
+      {askedAfterTheMove ? <MovedToDefaultNotice path="/admin/sources" /> : null} {/* voc-eval break */}
       {mayUseDeployment && workspace !== null ? <ScopeSwitch scope={scope} onChange={setScope} /> : null}
       {deploymentShown ? (
         <Notice variant="banner" tone="warn" role="note" icon={Info} text={t('deploymentSources.notice')} />
```

## Red

```
     × once the deployment has moved into default, offers no Deployment scope and shows the workspace's, ?scope=deployment too 126ms
 Test Files  1 failed (1)
      Tests  1 failed | 12 skipped (13)
 FAIL  src/pages/Settings/DataSourcesPage.test.tsx > this workspace's sources (the page's default) > once the deployment has moved into default, offers no Deployment scope and shows the workspace's, ?scope=deployment too
Error: expect(element).toHaveAttribute("href", "/workspace/default/admin/sources/plugins") // element.getAttribute("href") === "/workspace/default/admin/sources/plugins"
Expected the element to have attribute:
Received:
 ❯ src/pages/Settings/DataSourcesPage.test.tsx:201:10
```

The failure is the test's own expectation, shown above.

## Green

After `DataSourcesPage.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/Settings/DataSourcesPage.test.tsx > this workspace's sources (the page's default) > once the deployment has moved into default, offers no Deployment scope and shows the workspace's, ?scope=deployment too 122ms
 Test Files  1 passed (1)
      Tests  1 passed | 12 skipped (13)
```

```
 ✓ src/pages/Settings/DataSourcesPage.test.tsx > this workspace's sources (the page's default) > once the deployment has moved into default, offers no Deployment scope and shows the workspace's, ?scope=deployment too 124ms
 Test Files  1 passed (1)
      Tests  1 passed | 12 skipped (13)
```

```
 ✓ src/pages/Settings/DataSourcesPage.test.tsx > this workspace's sources (the page's default) > once the deployment has moved into default, offers no Deployment scope and shows the workspace's, ?scope=deployment too 123ms
 Test Files  1 passed (1)
      Tests  1 passed | 12 skipped (13)
```

## Reasons

- **Tests the item.** Once the deployment has moved into default, offers no Deployment scope and shows the workspace's, ?scope=deployment too.
- **Real path.** The real DataSourcesPage, MovedToDefaultNotice and api client render; fetch, the config store, runtime config, auth and the plugin list are stand-ins.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the notice for a Deployment scope asked for after the move links to default's Sources section instead of its Source settings page), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
