---
item: 7.309.00
test: voc-datalake/frontend/src/workspace/WorkspaceGate.firstRun.test.tsx::the first run where GET /me/workspaces says a workspace is required > shows a platform admin "Create your first workspace" with the console's form open when no workspace exists, and no page behind it
digest: 24ab8d0f24d1531cc50eb746c12bc7f3f46340e84def2782d5cbf17b74d29de3
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/author
sha: 3a35cad73b128a20ffa7b746ada12ae80d8581e5
tree: 6d50bd377617f86a683cd066d7f8637b37b34377
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-S12a-2b, the web app's first run on a deployment born on workspaces: `GET /me/workspaces` says a workspace is required with the switch on, and outside a workspace the app then shows the picker or the first run, never a page without a workspace: a platform admin chooses one of the deployment's workspaces or creates the first, anyone else is told to ask to be invited; a 409 `workspace_required` says the same.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/workspace/WorkspaceGate.firstRun.test.tsx -t '^the first run where GET \/me\/workspaces says a workspace is required > shows a platform admin "Create your first workspace" with the console'"'"'s form open when no workspace exists, and no page behind it$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

## Break

The first run is titled as the platform choice, not "Create your first workspace".

```diff
diff --git a/voc-datalake/frontend/src/workspace/WorkspaceChoice.tsx b/voc-datalake/frontend/src/workspace/WorkspaceChoice.tsx
--- a/voc-datalake/frontend/src/workspace/WorkspaceChoice.tsx
+++ b/voc-datalake/frontend/src/workspace/WorkspaceChoice.tsx
@@ -187,7 +187,7 @@
   if (query.isPending && !firstRunShown) return <PageLoader />
   if (none || firstRunShown) {
     return (
-      <GatePage title={t('workspaces.firstRun.title')} body={t('workspaces.firstRun.body')}>
+      <GatePage title={t('workspaces.platformChoice.title')} body={t('workspaces.firstRun.body')}>
         <CreateWorkspaceForm onCreated={(workspace) => enterWorkspace(workspace)} />
       </GatePage>
     )
```

## Red

The recorded break replayed on this tree:

```
 × src/workspace/WorkspaceGate.firstRun.test.tsx > the first run where GET /me/workspaces says a workspace is required > shows a platform admin "Create your first workspace" with the console's form open when no workspace exists, and no page behind it 5022ms
 Test Files  1 failed (1)
      Tests  1 failed | 10 skipped (11)
 FAIL  src/workspace/WorkspaceGate.firstRun.test.tsx > the first run where GET /me/workspaces says a workspace is required > shows a platform admin "Create your first workspace" with the console's form open when no workspace exists, and no page behind it
TestingLibraryElementError: Unable to find role="heading" and name "Create your first workspace"
```

## Green

Three runs after restoring (byte-equal), one at a time.

```
 ✓ src/workspace/WorkspaceGate.firstRun.test.tsx > the first run where GET /me/workspaces says a workspace is required > shows a platform admin "Create your first workspace" with the console's form open when no workspace exists, and no page behind it 97ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

```
 ✓ src/workspace/WorkspaceGate.firstRun.test.tsx > the first run where GET /me/workspaces says a workspace is required > shows a platform admin "Create your first workspace" with the console's form open when no workspace exists, and no page behind it 101ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

```
 ✓ src/workspace/WorkspaceGate.firstRun.test.tsx > the first run where GET /me/workspaces says a workspace is required > shows a platform admin "Create your first workspace" with the console's form open when no workspace exists, and no page behind it 98ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

## Reasons

- **Tests the item.** Shows a platform admin "Create your first workspace" with the console's form open when no workspace exists, and no page behind it.
- **Real path.** The real workspace gate and its pages (`WorkspaceGate.tsx`, `WorkspaceChoice.tsx`, `gateDecision.ts`) rendered over the suite's API stubs; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the first run is titled as the platform choice, not "Create your first workspace"), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Re-recorded** by voc-eval3/1: on the train's 7.330.00 (at 3a35cad73): WorkspaceGate.firstRun.test.tsx changed (one case retitled, not this one), so this test's digest moved; its assertions are unchanged. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
