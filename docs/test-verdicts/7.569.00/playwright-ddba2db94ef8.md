---
item: 7.569.00
test: voc-datalake/frontend/e2e/tests/workspaces.spec.ts::workspaces > a deployment moved into default > from /agents the picker shows, never the app; inside acme every agents call names acme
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
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/workspaces.spec.ts -g '(^| )workspaces a deployment moved into default from \/agents the picker shows, never the app; inside acme every agents call names acme$'
```

Run on the dev mock of my scratch tree, through the repository's own `scripts/mock-e2e.sh` (a fresh mock and Vite each
run; its Playwright command this one, from the repository root, with the mock's ports in `E2E_SITE`/`E2E_API`, and
`--reporter=line --retries=0` appended: no retry; the switched pass runs nothing). At train 53's 76fb3cb56 (voc-mp-work's
HEAD), in a scratch tree whose files were made equal to it.

## Break

Every agents call goes in the deployment's scope even after the move (`deploymentCallScope()`, which names the open workspace once moved, replaced by `'deployment'`), so inside acme the agents calls name no workspace. voc-eval's draft, proven here. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/api/agentsApi.ts
+++ b/voc-datalake/frontend/src/api/agentsApi.ts
@@ -1,1 +1,1 @@
-  fetchInScope<T>(endpoint, options, deploymentCallScope())
+  fetchInScope<T>(endpoint, options, 'deployment') // voc-eval break
```

## Red

```
[1/1] [admin] › tests/workspaces.spec.ts:157:5 › workspaces › a deployment moved into default › from /agents the picker shows, never the app; inside acme every agents call names acme
  1) [admin] › tests/workspaces.spec.ts:157:5 › workspaces › a deployment moved into default › from /agents the picker shows, never the app; inside acme every agents call names acme 
    Error: workspaces-05-moved-agents: <out>/screens/admin-dark-workspaces-05-moved-agents.png
    expect(received).toEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    +   "Error: expect(received).toStrictEqual(expected) // deep equality",
      115 | export async function assertStep(page: Page, role: Role, step: string, action: (recorder: StepRecorder) => Promise<void>): Promise<void> {
      116 |   const { record, problems } = await runStep({ page, role, theme: 'dark', step, action })
    > 117 |   expect(problems, `${step}: ${record.screenshot ?? ''}`).toEqual([])
      118 | }
      119 |
      120 | export function site(pathname: string): string {
    Error Context: <out>/artifacts/workspaces-workspaces-a-de-3305a-very-agents-call-names-acme-admin/error-context.md
    Error Context: <out>/artifacts/workspaces-workspaces-a-de-3305a-very-agents-call-names-acme-admin/error-context.md
    Error Context: <out>/artifacts/workspaces-workspaces-a-de-3305a-very-agents-call-names-acme-admin/error-context.md
  1 failed
    [admin] › tests/workspaces.spec.ts:157:5 › workspaces › a deployment moved into default › from /agents the picker shows, never the app; inside acme every agents call names acme 
```

The spec's own assertion failed, shown above.

The spec's step runs through its helper `assertStep`, which gathers the step's failures and expects none. The one gathered is a `toStrictEqual`, and this step's only one is line 173's `expect(workspaceIds(agents)).toStrictEqual([acme's id])`: the agents calls named no workspace. Line 172's `toBeGreaterThan(0)` passed.

## Green

Three runs on the tree as it is (the break restored from a byte copy, compared equal), each on a fresh mock and Vite, with no retry:

```
[1/1] [admin] › tests/workspaces.spec.ts:157:5 › workspaces › a deployment moved into default › from /agents the picker shows, never the app; inside acme every agents call names acme
  1 passed (5.0s)
```

```
[1/1] [admin] › tests/workspaces.spec.ts:157:5 › workspaces › a deployment moved into default › from /agents the picker shows, never the app; inside acme every agents call names acme
  1 passed (5.3s)
```

```
[1/1] [admin] › tests/workspaces.spec.ts:157:5 › workspaces › a deployment moved into default › from /agents the picker shows, never the app; inside acme every agents call names acme
  1 passed (5.9s)
```

## Reasons

- **tests_item**: the spec's step is the item's rule for a moved route family: after the move, /agents shows the workspace picker and never the app, and inside acme every agents call (but the issues source, which CHANGELOG 7.569.00 names as not in it) carries acme's `X-Workspace-Id`.
- **real_path**: the real app (Vite over the scratch frontend) against the dev mock's fictional workspaces, with the
  mock set to a moved deployment (`PUT /__mock/workspaces` `moved: true`, checked by the describe's `beforeAll`), driven
  through the page; what it asserts is the app's own (its picker, its notice and link, its switch, its request headers).
- **fails_on_break**: with the break above the spec fails at its own `expect(workspaceIds(agents)).toStrictEqual([acme's id])` (line 171): the agents calls carry no workspace. The picker steps before it pass, and the page does not crash.
- **not_tautology**: the names, ids and sentences are the spec's literals and the mock's seed; the break changes only
  the product line above.
- **stable_3x**: three green runs with `--retries=0`.
- **runs_in_gate**: a spec in the mock run's list, named by `-g`, run alone on its own fresh mock; it has no skip, and runs in the mock run's one project, admin.
- **Judged again** by voc-eval2/1 on tree 028bb3d3 at 25bdf7c73 (train 54's carry added a case to this spec, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree ed61c830 at b9d92a780 (train 55's carry changed this spec, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
