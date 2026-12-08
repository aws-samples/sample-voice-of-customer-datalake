---
item: 7.240.00
test: voc-datalake/frontend/e2e/tests/deployment-data-notice.spec.ts::the deployment data note > Projects in a workspace other than default says its data is the deployment’s
digest: 119414e7a569e9f7072f1ebfbb3dfb904144b63cf25b3932f647994e5ded7e0f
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

Before the flip, a workspace other than default shows a note on the pages that show or write the deployment's data,
naming the workspace: Projects inside the mock's Acme Outfitters says that projects, people, agents, feedback boards,
company settings and the home brief are shared across the deployment, and what is made there is not Acme's alone.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/deployment-data-notice.spec.ts -g '(^| )the deployment data note Projects in a workspace other than default says its data is the deployment’s$'
```

Run on the dev mock of a scratch tree whose `voc-datalake/frontend` and `scripts` were made equal to train 28's frozen tip (the `tree` above), with its staged landing fix (tree b769940a) overlaid, through the repository's own `scripts/mock-e2e.sh` (a fresh mock API and Vite for each run), narrowed by `-g`, `--retries=0`, one worker. The author's tree was not edited; the servers were stopped after each run.

## Break

The Projects page does not show the note.

```diff
diff --git a/voc-datalake/frontend/src/pages/Projects/Projects.tsx b/voc-datalake/frontend/src/pages/Projects/Projects.tsx
--- a/voc-datalake/frontend/src/pages/Projects/Projects.tsx
+++ b/voc-datalake/frontend/src/pages/Projects/Projects.tsx
@@ -234,7 +234,6 @@
           {t('newProject')}
         </button>
       </div>
-      <DeploymentDataNotice />
 
       <CreateProjectModal
         isOpen={showCreate}
```

## Red

```
[1/1] [admin] › tests/deployment-data-notice.spec.ts:41:3 › the deployment data note › Projects in a workspace other than default says its data is the deployment’s
  1) [admin] › tests/deployment-data-notice.spec.ts:41:3 › the deployment data note › Projects in a workspace other than default says its data is the deployment’s
    Error: expect(locator).toBeVisible() failed
    Locator: getByRole('note').filter({ hasText: /^Projects, people, agents, company settings and the home brief are shared across the deployment until workspaces are switched on/ })
    Expected: visible
    Timeout: 15000ms
    Error: element(s) not found
      51 |     await expect(page.getByRole('heading', { level: 1, name: 'Projects' })).toBeVisible()
      52 |     const note = page.getByRole('note').filter({ hasText: NOTE })
    > 53 |     await expect(note).toBeVisible()
      54 |     await expect(note).toContainText(ACME_END)
      55 |   })
      56 | })
  1 failed
    [admin] › tests/deployment-data-notice.spec.ts:41:3 › the deployment data note › Projects in a workspace other than default says its data is the deployment’s
```

The spec's own `toBeVisible()` on the note failed.

## Green

Restored from a byte copy (compared equal), then three runs, each on a fresh mock and Vite, with no retry:

```
[1/1] [admin] › tests/deployment-data-notice.spec.ts:41:3 › the deployment data note › Projects in a workspace other than default says its data is the deployment’s
  1 passed (4.1s)
```

```
[1/1] [admin] › tests/deployment-data-notice.spec.ts:41:3 › the deployment data note › Projects in a workspace other than default says its data is the deployment’s
  1 passed (4.0s)
```

```
[1/1] [admin] › tests/deployment-data-notice.spec.ts:41:3 › the deployment data note › Projects in a workspace other than default says its data is the deployment’s
  1 passed (3.5s)
```

## Reasons

- **tests_item**: inside a workspace other than default, Projects shows the note, naming the workspace: the item's
  banner.
- **real_path**: the real app (vite over the scratch frontend) against the dev mock, entered through the workspace
  picker and the sidebar as a person does; the mock answers `deployment_shared` for every workspace but default.
- **fails_on_break**: with the break, the note's `toBeVisible()` fails at its own step.
- **not_tautology**: the note's words and the workspace's name are the spec's literals and the mock's workspace.
- **stable_3x**: three green runs, 1 passed each, with `--retries=0`.
- **runs_in_gate**: a test in the mock run's spec list, named by `-g`, run alone on its own fresh mock. The spec in
  its own order passes too (2 passed, on a fresh mock): its outside case runs with the mock's workspaces off, before
  this one switches them on.

**Re-recorded** by voc-eval/248 on voc-lead's train 28 (at f8fa1920e, tree fd6b0120; staged tree b769940a) as 7.240.00: a later carry edited this test's spec or its chain, which moved its digest. The Break is the record's own (applied as the line replaced by an empty `{null}`, which renders nothing, as its removal does); the Red and Green are this run's. The Item and Reasons are the earlier verdict's, which still hold.
