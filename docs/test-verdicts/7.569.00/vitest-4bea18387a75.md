---
item: 7.569.00
test: voc-datalake/frontend/src/pages/Settings/DataSourcesPage.test.tsx::this workspace's sources (the page's default) > once the deployment has moved into default, offers no Deployment scope and shows the workspace's, ?scope=deployment too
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Settings/DataSourcesPage.test.tsx -t '^this workspace'"'"'s sources \(the page'"'"'s default\) > once the deployment has moved into default, offers no Deployment scope and shows the workspace'"'"'s, \?scope=deployment too$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to 25bdf7c73 (the `tree` above), nothing overlaid, recorded at 25bdf7c73.

## Break

The notice for a Deployment scope asked for after the move links to default's Sources tab instead of its Source settings page (the earlier verdict's rule, refitted to the link 7.570.00 builds with adminPath).

```diff
diff --git a/voc-datalake/frontend/src/pages/Settings/DataSourcesPage.tsx b/voc-datalake/frontend/src/pages/Settings/DataSourcesPage.tsx
--- a/voc-datalake/frontend/src/pages/Settings/DataSourcesPage.tsx
+++ b/voc-datalake/frontend/src/pages/Settings/DataSourcesPage.tsx
@@ -106,7 +106,7 @@
     <>
       {/* A deep link to one source's card (deploymentSourcePath) keeps that card in default. */}
       {askedAfterTheMove
-        ? <MovedToDefaultNotice path={adminPath({ tab: 'sources', section: 'plugins', item: openSource })} />
+        ? <MovedToDefaultNotice path={adminPath({ tab: 'sources', item: openSource })} />
         : null}
       {mayUseDeployment && workspace !== null ? <ScopeSwitch scope={scope} onChange={setScope} /> : null}
       {deploymentShown ? (
```

## Red

```
     × once the deployment has moved into default, offers no Deployment scope and shows the workspace's, ?scope=deployment too 120ms
 Test Files  1 failed (1)
      Tests  1 failed | 13 skipped (14)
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
 ✓ src/pages/Settings/DataSourcesPage.test.tsx > this workspace's sources (the page's default) > once the deployment has moved into default, offers no Deployment scope and shows the workspace's, ?scope=deployment too 120ms
 Test Files  1 passed (1)
      Tests  1 passed | 13 skipped (14)
```

```
 ✓ src/pages/Settings/DataSourcesPage.test.tsx > this workspace's sources (the page's default) > once the deployment has moved into default, offers no Deployment scope and shows the workspace's, ?scope=deployment too 116ms
 Test Files  1 passed (1)
      Tests  1 passed | 13 skipped (14)
```

```
 ✓ src/pages/Settings/DataSourcesPage.test.tsx > this workspace's sources (the page's default) > once the deployment has moved into default, offers no Deployment scope and shows the workspace's, ?scope=deployment too 116ms
 Test Files  1 passed (1)
      Tests  1 passed | 13 skipped (14)
```

## Reasons

- **Tests the item.** Once the deployment has moved into default, offers no Deployment scope and shows the workspace's, ?scope=deployment too.
- **Real path.** The real DataSourcesPage, MovedToDefaultNotice and api client render; fetch, the config store, runtime config, auth and the plugin list are stand-ins.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the notice for a Deployment scope asked for after the move links to default's Sources tab instead of its Source settings page (the earlier verdict's rule, refitted to the link 7.570.00 builds with adminPath)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
