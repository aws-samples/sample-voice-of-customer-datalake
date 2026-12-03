---
item: 7.240.00
test: voc-datalake/frontend/e2e/tests/deployment-data-notice.spec.ts::the deployment data note > Projects in a workspace other than default says its data is the deployment’s
digest: eb60f13c82c39b3646b0db41c59560b85bc67d49d6d1daffbf70749217e694cf
verdict: ACCEPT
evaluator: voc-eval/148
author: voc-mp-c/author
sha: f1e2cd199
tree: ba4b891cfeb66df324f077d60885c31a4793f425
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

Run on the dev mock of a scratch tree whose `voc-datalake/frontend` was made equal to the carry's staged tree (the
`tree` above), through the repository's own `scripts/mock-e2e.sh` (a fresh mock API and vite for each run), its
Playwright command narrowed by `-g` to this test (`Projects in a workspace other than default`), `--retries=0`, one
worker, from the scratch tree's `e2e` folder. The spec's `beforeAll` switches the mock's workspaces on and its
`afterAll` off. The author's tree was not edited; the servers were stopped after each run.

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
    Locator: getByRole('note').filter({ hasText: /^Projects, people, agents, feedback boards, company settings and the home brief are shared across the deployment until workspaces are switched on/ })
    Expected: visible
    Timeout: 15000ms
    Error: element(s) not found
      - Expect "toBeVisible" getByRole('note').filter({ hasText: /^Projects, people, agents, feedback boards, company settings and the home brief are shared across the deployment until workspaces are switched on/ }) with timeout 15000ms
      - waiting for getByRole('note').filter({ hasText: /^Projects, people, agents, feedback boards, company settings and the home brief are shared across the deployment until workspaces are switched on/ })
      51 |     await expect(page.getByRole('heading', { level: 1, name: 'Projects' })).toBeVisible()
      52 |     const note = page.getByRole('note').filter({ hasText: NOTE })
    > 53 |     await expect(note).toBeVisible()
      54 |     await expect(note).toContainText(ACME_END)
      55 |   })
      56 | })
  1 failed
    [admin] › tests/deployment-data-notice.spec.ts:41:3 › the deployment data note › Projects in a workspace other than default says its data is the deployment’s
```

The spec's own `toBeVisible()` on the note failed: the page showed none.

## Green

Restored from a byte copy (compared equal), then three runs, each on a fresh mock and vite, with no retry:

```
  1 passed (4.5s)
```

```
  1 passed (3.9s)
```

```
  1 passed (3.8s)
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
