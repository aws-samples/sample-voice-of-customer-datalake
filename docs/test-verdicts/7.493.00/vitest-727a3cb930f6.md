---
item: 7.493.00
test: voc-datalake/frontend/src/pages/FeatureRequests/FeatureRequests.test.tsx::the page tabs > in a workspace opens its own Insights, with the admin’s Enrich (7.493.00: the enrich acts in the workspace)
digest: 8dd9469c3f2a38cb773007bf99cf2bce4d1438a333f12aa8ad9ed4bf056ad74e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 418943abe
tree: f3ee30ba10b1e049c94ba42b1178cd2fe9b64d9b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h, the feedback boards' workspace form, B2b-2 (voc-mp-g's design, voc-lead.md 21:15; on B2b-1, 7.492.00): a workspace's requests are enriched in that workspace.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/FeatureRequests/FeatureRequests.test.tsx -t '^the page tabs > in a workspace opens its own Insights, with the admin’s Enrich \(7\.493\.00: the enrich acts in the workspace\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to train 33's frozen tip (the `tree` above), with its staged landing fix (tree 1dfa6384) overlaid, recorded at 418943abe.

## Break

In a workspace, the Insights tab hides the board admin's Enrich.

```diff
diff --git a/voc-datalake/frontend/src/pages/FeatureRequests/FeatureRequests.tsx b/voc-datalake/frontend/src/pages/FeatureRequests/FeatureRequests.tsx
--- a/voc-datalake/frontend/src/pages/FeatureRequests/FeatureRequests.tsx
+++ b/voc-datalake/frontend/src/pages/FeatureRequests/FeatureRequests.tsx
@@ -54,10 +54,13 @@
   )
 }
 
+import { useCurrentWorkspace } from '../../workspace/currentWorkspace' // voc-eval break
 function Boards() {
   const { t } = useTranslation('featureRequests')
   const query = useBoardList()
-  const isAdmin = useConfiguresBoards(query.data?.viewer)
+  const inWorkspace = useCurrentWorkspace() !== null // voc-eval break
+  const onInsights = useLocation().pathname === INSIGHTS_PATH // voc-eval break
+  const isAdmin = useConfiguresBoards(query.data?.viewer) && !(inWorkspace && onInsights) // voc-eval break
   const [tab, setTab] = usePageTab()
   return (
     <>
```

## Red

```
     × in a workspace opens its own Insights, with the admin’s Enrich (7.493.00: the enrich acts in the workspace) 5031ms
 Test Files  1 failed (1)
      Tests  1 failed | 24 skipped (25)
 FAIL  src/pages/FeatureRequests/FeatureRequests.test.tsx > the page tabs > in a workspace opens its own Insights, with the admin’s Enrich (7.493.00: the enrich acts in the workspace)
TestingLibraryElementError: Unable to find an element with the text: 3 boards, admin true. This could be because the text is broken up by multiple elements. In this case, you can provide a function for your text matcher to make your matcher more flexible.
 ❯ waitForWrapper node_modules/@testing-library/dom/dist/wait-for.js:163:27
 ❯ src/pages/FeatureRequests/FeatureRequests.test.tsx:268:27
```

The failure is the test's own expectation, shown above.

## Green

After `FeatureRequests.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/FeatureRequests/FeatureRequests.test.tsx > the page tabs > in a workspace opens its own Insights, with the admin’s Enrich (7.493.00: the enrich acts in the workspace) 49ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
```

```
 ✓ src/pages/FeatureRequests/FeatureRequests.test.tsx > the page tabs > in a workspace opens its own Insights, with the admin’s Enrich (7.493.00: the enrich acts in the workspace) 48ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
```

```
 ✓ src/pages/FeatureRequests/FeatureRequests.test.tsx > the page tabs > in a workspace opens its own Insights, with the admin’s Enrich (7.493.00: the enrich acts in the workspace) 48ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
```

## Reasons

- **Tests the item.** In a workspace opens its own Insights, with the admin’s Enrich (7.493.00: the enrich acts in the workspace).
- **Real path.** The page's own Insights tab and its admin check (frontend/src/pages/FeatureRequests/FeatureRequests.tsx), rendered as the app renders it with the API's answers faked at fetch; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (in a workspace, the Insights tab hides the board admin's Enrich), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
