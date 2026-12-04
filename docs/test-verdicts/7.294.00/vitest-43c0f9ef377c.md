---
item: 7.294.00
test: voc-datalake/frontend/src/pages/FeatureRequests/FeatureBoard.test.tsx::promoting a request to a project > in a workspace that still shares the deployment's people (3h-S12a-1: even with its projects split) > says why up front and keeps Promote off, so no project is made for a Promote the server refuses
digest: e0a2663db5ade25cd02f85b45297f826ea26aaec74701f8ff58c0f155480b326
verdict: ACCEPT
evaluator: voc-eval/221
author: voc-mp-e/author
sha: 2c21dbb4c
tree: 70fee7cb4fa23d12dc33750fe590d17aa5af61b4
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-S12a-1, the projects' switch: `-c workspacesNative=true` sets `PROJECTS_RESOLVE=true` on every Lambda, Python and Node, which the projects API and the stream read once at start (anything but `true` is off); a project route not per workspace yet answers a 409 that names its slice; the shared stores (people, a Promote, the automations) stay refused in any workspace with the switch on, and the web app keeps their writes off up front.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/FeatureRequests/FeatureBoard.test.tsx -t '^promoting a request to a project > in a workspace that still shares the deployment'"'"'s people \(3h-S12a-1: even with its projects split\) > says why up front and keeps Promote off, so no project is made for a Promote the server refuses$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 2c21dbb4c, the carry's base.

## Break

Promote stays on in a workspace that still shares the deployment's people.

```diff
diff --git a/voc-datalake/frontend/src/pages/FeatureRequests/PromotePanel.tsx b/voc-datalake/frontend/src/pages/FeatureRequests/PromotePanel.tsx
--- a/voc-datalake/frontend/src/pages/FeatureRequests/PromotePanel.tsx
+++ b/voc-datalake/frontend/src/pages/FeatureRequests/PromotePanel.tsx
@@ -70,7 +70,7 @@
   // (said only once the server answered that it shares: while the answer is coming, Promote is simply off)
   const shared = useDeploymentShared()
   const sharedText = useSharedRefusalText()
-  const ready = !refused && choice !== '' && (choice !== NEW_PROJECT || newName.trim() !== '')
+  const ready = choice !== '' && (choice !== NEW_PROJECT || newName.trim() !== '')
   return (
     <section className="card p-3 space-y-3" aria-label={t('promote.title')}>
       <h3 className="text-sm font-medium text-text">{t('promote.title')}</h3>
```

## Red

```
       × says why up front and keeps Promote off, so no project is made for a Promote the server refuses 212ms
 Test Files  1 failed (1)
      Tests  1 failed | 24 skipped (25)
 FAIL  src/pages/FeatureRequests/FeatureBoard.test.tsx > promoting a request to a project > in a workspace that still shares the deployment's people (3h-S12a-1: even with its projects split) > says why up front and keeps Promote off, so no project is made for a Promote the server refuses
Error: expect(element).toBeDisabled()
Received element is not disabled:
 ❯ src/pages/FeatureRequests/FeatureBoard.test.tsx:312:62
```

The failure is the test's own expectation, shown above.

## Green

After `PromotePanel.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/FeatureRequests/FeatureBoard.test.tsx > promoting a request to a project > in a workspace that still shares the deployment's people (3h-S12a-1: even with its projects split) > says why up front and keeps Promote off, so no project is made for a Promote the server refuses 208ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
```

```
 ✓ src/pages/FeatureRequests/FeatureBoard.test.tsx > promoting a request to a project > in a workspace that still shares the deployment's people (3h-S12a-1: even with its projects split) > says why up front and keeps Promote off, so no project is made for a Promote the server refuses 205ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
```

```
 ✓ src/pages/FeatureRequests/FeatureBoard.test.tsx > promoting a request to a project > in a workspace that still shares the deployment's people (3h-S12a-1: even with its projects split) > says why up front and keeps Promote off, so no project is made for a Promote the server refuses 195ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
```

## Reasons

- **Tests the item.** Says why up front and keeps Promote off, so no project is made for a Promote the server refuses.
- **Real path.** The real board page and its Promote panel (`PromotePanel.tsx`, `workspace/sharedUntilSwitched.ts`) rendered with the suite's fake board API and the current workspace's server answer stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (promote stays on in a workspace that still shares the deployment's people), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
