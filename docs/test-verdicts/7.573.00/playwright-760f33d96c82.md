---
item: 7.573.00
test: voc-datalake/frontend/e2e/tests/workspaces.spec.ts::workspaces > a deployment moved into default > Users sends people to the workspace's Members, with no Invite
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

The route split's Users item (7.573.00, voc-mp-g; docs/multi-workspace.md (e4)): once the deployment has moved into its default workspace, Administration's Users sends people to the workspace's Members (a new user and a group change are the workspace's then), with no Invite person, and the link leads to acme's Members.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/workspaces.spec.ts -g '(^| )workspaces a deployment moved into default Users sends people to the workspace'"'"'s Members, with no Invite$'
```

Run on the dev mock of my scratch tree, through the repository's own `scripts/mock-e2e.sh` (a fresh mock and Vite each
run; its Playwright command this one, from the repository root, with the mock's ports in `E2E_SITE`/`E2E_API`, and
`--reporter=line --retries=0` appended: no retry; the switched pass runs nothing). At train 55's b9d92a780 (voc-mp-work's
HEAD), in a scratch tree whose files were made equal to it.

## Break

Once moved, Users still offers Invite person (`UsersHeader`'s `moved ? null :` made `false`); the moved notice and its link to Members stay. Mine. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/components/UserAdmin/UserAdmin.tsx
+++ b/voc-datalake/frontend/src/components/UserAdmin/UserAdmin.tsx
@@ -1,1 +1,1 @@
-      {moved ? null : (
+      {false ? null : ( // voc-eval2 break
```

## Red

```
[1/1] [admin] › tests/workspaces.spec.ts:205:5 › workspaces › a deployment moved into default › Users sends people to the workspace's Members, with no Invite
  1) [admin] › tests/workspaces.spec.ts:205:5 › workspaces › a deployment moved into default › Users sends people to the workspace's Members, with no Invite 
    Error: workspaces-08-moved-users: <out>/screens/admin-dark-workspaces-08-moved-users.png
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
    Error Context: <out>/artifacts/workspaces-workspaces-a-de-3d70e-ce-s-Members-with-no-Invite-admin/error-context.md
    Error Context: <out>/artifacts/workspaces-workspaces-a-de-3d70e-ce-s-Members-with-no-Invite-admin/error-context.md
    Error Context: <out>/artifacts/workspaces-workspaces-a-de-3d70e-ce-s-Members-with-no-Invite-admin/error-context.md
  1 failed
    [admin] › tests/workspaces.spec.ts:205:5 › workspaces › a deployment moved into default › Users sends people to the workspace's Members, with no Invite 
```

The spec's own assertion failed, shown above.

The spec's step runs through its helper `assertStep`, which gathers the step's failures and expects none. The one gathered is a `toHaveCount`, and this step's only one is line 210's `expect(getByRole('button', { name: /Invite/ })).toHaveCount(0)`: Invite person was offered again. The link's `toHaveAttribute` before it passed.

## Green

Three runs on the tree as it is (the break restored from a byte copy, compared equal), each on a fresh mock and Vite, with no retry:

```
[1/1] [admin] › tests/workspaces.spec.ts:205:5 › workspaces › a deployment moved into default › Users sends people to the workspace's Members, with no Invite
  1 passed (3.4s)
```

```
[1/1] [admin] › tests/workspaces.spec.ts:205:5 › workspaces › a deployment moved into default › Users sends people to the workspace's Members, with no Invite
  1 passed (3.4s)
```

```
[1/1] [admin] › tests/workspaces.spec.ts:205:5 › workspaces › a deployment moved into default › Users sends people to the workspace's Members, with no Invite
  1 passed (3.5s)
```

## Reasons

- **tests_item**: the spec's step is the item's rule for Users after the move: the notice's link opens acme's Members, no Invite is offered, and the link leads to Members (its heading and its people), not a dead end.
- **real_path**: the real app (Vite over the scratch frontend) against the dev mock's fictional workspaces, with the
  mock set to a moved deployment (`PUT /__mock/workspaces` `moved: true`, checked by the describe's `beforeAll`), driven
  through the page; what it asserts is the app's own (its picker, its notice and link, its switch, its request headers).
- **fails_on_break**: with the break above the spec fails at its own `expect(getByRole('button', { name: /Invite/ })).toHaveCount(0)`, after the link's `toHaveAttribute` passed on the drawn page.
- **not_tautology**: the names, ids and sentences are the spec's literals and the mock's seed; the break changes only
  the product line above.
- **stable_3x**: three green runs with `--retries=0`.
- **runs_in_gate**: a spec in the mock run's list, named by `-g`, run alone on its own fresh mock; the mock run's one project is admin, so its skip (Users are an administrator's: every role but admin) does not fire.
