---
item: 7.569.00
test: voc-datalake/frontend/e2e/tests/workspaces.spec.ts::workspaces > a deployment moved into default > Data sources offers no Deployment scope, ?scope=deployment showing acme's own
digest: 608725e310a3826673fe597178f0db51881117c18489d79e71e439ee29684284
verdict: ACCEPT
evaluator: voc-eval2/1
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

The route split's slice E, the web app (7.569.00, voc-mp-g; docs/multi-workspace.md (e4)): once the deployment has moved into its default workspace (`GET /me/workspaces` answers `deployment_moved: true`), the web app follows the server's slices A and B: a moved route's calls name the workspace, and Administration's Deployment-scope editors whose writes moved say where they went.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/workspaces.spec.ts -g '(^| )workspaces a deployment moved into default Data sources offers no Deployment scope, \?scope=deployment showing acme'"'"'s own$'
```

Run on the dev mock of my scratch tree, through the repository's own `scripts/mock-e2e.sh` (a fresh mock and Vite each
run; its Playwright command this one, from the repository root, with the mock's ports in `E2E_SITE`/`E2E_API`, and
`--reporter=line --retries=0` appended: no retry; the switched pass runs nothing). At train 53's 76fb3cb56 (voc-mp-work's
HEAD), in a scratch tree whose files were made equal to it.

## Break

A platform administrator is still offered the Deployment scope after the move (`&& !moved` dropped), so Data sources shows its This workspace | Deployment switch again. voc-eval's draft, proven here. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Settings/DataSourcesPage.tsx
+++ b/voc-datalake/frontend/src/pages/Settings/DataSourcesPage.tsx
@@ -1,1 +1,1 @@
-  const mayUseDeployment = platformAdministrator && !moved
+  const mayUseDeployment = platformAdministrator // voc-eval break
```

## Red

```
[1/1] [admin] › tests/workspaces.spec.ts:177:5 › workspaces › a deployment moved into default › Data sources offers no Deployment scope, ?scope=deployment showing acme's own
  1) [admin] › tests/workspaces.spec.ts:177:5 › workspaces › a deployment moved into default › Data sources offers no Deployment scope, ?scope=deployment showing acme's own 
    Error: workspaces-06-moved-sources: <out>/screens/admin-dark-workspaces-06-moved-sources.png
    expect(received).toEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    +   "Error: expect(locator).toHaveCount(expected) failed",
      115 | export async function assertStep(page: Page, role: Role, step: string, action: (recorder: StepRecorder) => Promise<void>): Promise<void> {
      116 |   const { record, problems } = await runStep({ page, role, theme: 'dark', step, action })
    > 117 |   expect(problems, `${step}: ${record.screenshot ?? ''}`).toEqual([])
      118 | }
      119 |
      120 | export function site(pathname: string): string {
    Error Context: <out>/artifacts/workspaces-workspaces-a-de-8c40e-ployment-showing-acme-s-own-admin/error-context.md
    Error Context: <out>/artifacts/workspaces-workspaces-a-de-8c40e-ployment-showing-acme-s-own-admin/error-context.md
    Error Context: <out>/artifacts/workspaces-workspaces-a-de-8c40e-ployment-showing-acme-s-own-admin/error-context.md
  1 failed
    [admin] › tests/workspaces.spec.ts:177:5 › workspaces › a deployment moved into default › Data sources offers no Deployment scope, ?scope=deployment showing acme's own 
```

The spec's own assertion failed, shown above.

The spec's step runs through its helper `assertStep`, which gathers the step's failures and expects none. The one gathered is a `toHaveCount`, and this step's only one is line 185's `expect(getByRole('radio', { name: 'Deployment' })).toHaveCount(0)`: the Deployment scope was offered again. The notice and its link before it passed.


## Green

Three runs on the tree as it is (the break restored from a byte copy, compared equal), each on a fresh mock and Vite, with no retry:

```
[1/1] [admin] › tests/workspaces.spec.ts:177:5 › workspaces › a deployment moved into default › Data sources offers no Deployment scope, ?scope=deployment showing acme's own
  1 passed (3.3s)
```

```
[1/1] [admin] › tests/workspaces.spec.ts:177:5 › workspaces › a deployment moved into default › Data sources offers no Deployment scope, ?scope=deployment showing acme's own
  1 passed (3.3s)
```

```
[1/1] [admin] › tests/workspaces.spec.ts:177:5 › workspaces › a deployment moved into default › Data sources offers no Deployment scope, ?scope=deployment showing acme's own
  1 passed (3.3s)
```

## Reasons

- **tests_item**: the spec's step is the item's rule for Data sources: once moved, a platform administrator who asks for `?scope=deployment` gets the moved notice and its link to default's Data sources, and no Deployment scope is offered.
- **real_path**: the real app (Vite over the scratch frontend) against the dev mock's fictional workspaces, with the
  mock set to a moved deployment (`PUT /__mock/workspaces` `moved: true`, checked by the describe's `beforeAll`), driven
  through the page; what it asserts is the app's own (its picker, its notice and link, its switch, its request headers).
- **fails_on_break**: with the break above the spec fails at its own `expect(getByRole('radio', { name: 'Deployment' })).toHaveCount(0)` (line 183), at its expect timeout. The notice and its link before it still pass (they read whether the scope was asked for after the move).
- **not_tautology**: the names, ids and sentences are the spec's literals and the mock's seed; the break changes only
  the product line above.
- **stable_3x**: three green runs with `--retries=0`, clean at train 55 too. At train 54, two earlier series were not kept: in one, the third green failed on the unbroken tree before the page drew at all (a blank screenshot, the step's first `toBeVisible`), under a machine load near 150 with a fresh Vite compiling on its first request; in the next, the red itself failed the same way, never reaching the break's line, so it was not taken. Train 54's kept series, run alone at a load of 53, is red at line 184's `toHaveCount` and then clean, as were train 53's three.
- **runs_in_gate**: a spec in the mock run's list, named by `-g`, run alone on its own fresh mock; the mock run's one project is admin, so its skip (the Deployment scope is a platform administrator's: every role but admin) does not fire.
- **Judged again** by voc-eval2/1 on tree 028bb3d3 at 25bdf7c73 (train 54's carry added a case to this spec, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree ed61c830 at b9d92a780 (train 55's carry changed this spec, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
