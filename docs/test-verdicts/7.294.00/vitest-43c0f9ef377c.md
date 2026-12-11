---
item: 7.294.00
test: voc-datalake/frontend/src/pages/FeatureRequests/FeatureBoard.test.tsx::promoting a request to a project > in a workspace that still shares the deployment's people (3h-S12a-1: even with its projects split) > says why up front and keeps Promote off, so no project is made for a Promote the server refuses
digest: f93bb2ca79708ede5a71269f92913073346882ff9ea693038020a3eb6ce7ca67
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: 7bbe541a2
tree: 4f6aa2cb36c470314b848f34248af0b4ae202b96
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
@@ -76,7 +76,7 @@
   const sharedText = useSharedRefusalText()
   const workspaceNote = inWorkspace ? t('promote.notInWorkspace') : null
   const note = shared ? sharedText : workspaceNote
-  const ready = !refused && choice !== '' && (choice !== NEW_PROJECT || newName.trim() !== '')
+  const ready = choice !== '' && (choice !== NEW_PROJECT || newName.trim() !== '')
   return (
     <section className="card p-3 space-y-3" aria-label={t('promote.title')}>
       <h3 className="text-sm font-medium text-text">{t('promote.title')}</h3>
```

## Red

```
Received element is not disabled:
 FAIL  src/pages/FeatureRequests/FeatureBoard.test.tsx > promoting a request to a project > in a workspace that still shares the deployment's people (3h-S12a-1: even with its projects split) > says why up front and keeps Promote off, so no project is made for a Promote the server refuses
Received element is not disabled:
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ src/pages/FeatureRequests/FeatureBoard.test.tsx > promoting a request to a project > in a workspace that still shares the deployment's people (3h-S12a-1: even with its projects split) > says why up front and keeps Promote off, so no project is made for a Promote the server refuses 273ms
Test Files  1 passed (1)
Tests  1 passed | 26 skipped (27)
```

```
✓ src/pages/FeatureRequests/FeatureBoard.test.tsx > promoting a request to a project > in a workspace that still shares the deployment's people (3h-S12a-1: even with its projects split) > says why up front and keeps Promote off, so no project is made for a Promote the server refuses 260ms
Test Files  1 passed (1)
Tests  1 passed | 26 skipped (27)
```

```
✓ src/pages/FeatureRequests/FeatureBoard.test.tsx > promoting a request to a project > in a workspace that still shares the deployment's people (3h-S12a-1: even with its projects split) > says why up front and keeps Promote off, so no project is made for a Promote the server refuses 273ms
Test Files  1 passed (1)
Tests  1 passed | 26 skipped (27)
```

## Reasons

- **Tests the item.** Says why up front and keeps Promote off, so no project is made for a Promote the server refuses.
- **Real path.** The real board page and its Promote panel (`PromotePanel.tsx`, `workspace/sharedUntilSwitched.ts`) rendered with the suite's fake board API and the current workspace's server answer stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (promote stays on in a workspace that still shares the deployment's people), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Re-recorded** by voc-eval/248 on voc-lead's train 28 (at f8fa1920e, run on its staged tree b3d007bc): its shared helper (`expectPromoteOffUpFront`) now types a new project's name before it checks the button, so only the refusal can hold Promote off (voc-lead's fifth landing fix, after this test passed its own break with the name left empty), which moved its digest. The Break is the earlier one's line on the code as it is now (B2a added a line beside it). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which hold again.
- **Judged again** by voc-eval2/1 on tree 4f6aa2cb at 7bbe541a2 (7.557.00's board writes moved its digest): the Break above, applied again, and its Red and Green are that run's, in a scratch tree equal to 7bbe541a2.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 7bbe541a2) as 7.294.00, taken for voc-eval (the Mac's 09:21: train 47's last records): a later carry edited this test's file or its chain, which moved its digest.
