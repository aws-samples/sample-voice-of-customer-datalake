---
item: 7.240.00
test: voc-datalake/frontend/src/workspace/DeploymentDataNotice.test.tsx::DeploymentDataNotice > says, by the workspace's name, that what is seen and created here is the deployment's
digest: 38b8ffd1b4b828382953e735ac91031ce56053b8b21b21d09e61d8f2dd9daf4a
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: f8fa1920e
tree: fd6b01208b4172fbde31b73924fdbfb02c1d65ad
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Before the flip, a workspace other than default says it still shows and writes the deployment's data (`GET /me/workspaces/current` `deployment_shared`), the pages that do show a note naming the workspace, and the writes that would land in the deployment's shared rows (a project's create, a Promote, a new list, adding or linking people) are refused there first with a 400 that says why (`shared_until_switched_on`).

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/workspace/DeploymentDataNotice.test.tsx -t '^DeploymentDataNotice > says, by the workspace'"'"'s name, that what is seen and created here is the deployment'"'"'s$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/frontend` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at f1e2cd199, the carry's base.

## Break

The note does not name the workspace.

```diff
diff --git a/voc-datalake/frontend/src/workspace/DeploymentDataNotice.tsx b/voc-datalake/frontend/src/workspace/DeploymentDataNotice.tsx
--- a/voc-datalake/frontend/src/workspace/DeploymentDataNotice.tsx
+++ b/voc-datalake/frontend/src/workspace/DeploymentDataNotice.tsx
@@ -26,7 +26,7 @@
       tone="warn"
       role="note"
       icon={Info}
-      text={t('workspaces.deploymentShared', { name: workspace.name })}
+      text={t('workspaces.deploymentShared', { name: '' })}
     />
   )
 }
```

## Red

```
     × says, by the workspace's name, that what is seen and created here is the deployment's 90ms
 Test Files  1 failed (1)
      Tests  1 failed | 12 skipped (13)
 FAIL  src/workspace/DeploymentDataNotice.test.tsx > DeploymentDataNotice > says, by the workspace's name, that what is seen and created here is the deployment's
Error: expect(element).toHaveTextContent()
Expected element to have text content:
Received:
 ❯ src/workspace/DeploymentDataNotice.test.tsx:40:18
```

## Green

After the file was copied back and compared byte-identical:

```
✓ src/workspace/DeploymentDataNotice.test.tsx > DeploymentDataNotice > says, by the workspace's name, that what is seen and created here is the deployment's 87ms
 Test Files  1 passed (1)
      Tests  1 passed | 12 skipped (13)
```

```
✓ src/workspace/DeploymentDataNotice.test.tsx > DeploymentDataNotice > says, by the workspace's name, that what is seen and created here is the deployment's 97ms
 Test Files  1 passed (1)
      Tests  1 passed | 12 skipped (13)
```

```
✓ src/workspace/DeploymentDataNotice.test.tsx > DeploymentDataNotice > says, by the workspace's name, that what is seen and created here is the deployment's 88ms
 Test Files  1 passed (1)
      Tests  1 passed | 12 skipped (13)
```

## Reasons

- **Tests the item.** Says, by the workspace's name, that what is seen and created here is the deployment's.
- **Real path.** The real `DeploymentDataNotice` with the app's own English strings; the current-workspace hooks are given the workspace and its flag as the API answers them.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the note does not name the workspace), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Re-recorded** by voc-eval/248 on voc-lead's train 28 (at f8fa1920e, run on its staged tree b769940a), for its own evaluator where that is another (voc-lead's split of train 28's moved entries): a later carry edited this test's file or its chain, which moved its digest. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
