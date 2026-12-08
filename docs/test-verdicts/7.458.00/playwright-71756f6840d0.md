---
item: 7.458.00
test: voc-datalake/frontend/e2e/tests/workspace-category-access.spec.ts::Members → Category access > a workspace admin limits a member to one category in the workspace
digest: 07e6079a3d6fa949330ff2c7d5dc32770755ce925eb65a341257adcab1330818
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k/author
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

A workspace's admins set a member's category access on the workspace's Members page: the row is the workspace's own, named by `X-Workspace-Id` and the member's sub, and the deployment's row is untouched.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/workspace-category-access.spec.ts -g '(^| )Members → Category access a workspace admin limits a member to one category in the workspace$'
```

Run on the dev mock of a scratch tree whose `voc-datalake/frontend` and `scripts` were made equal to train 28's frozen tip (the `tree` above), with its staged landing fix (tree 7b4f5c9c) overlaid, through the repository's own `scripts/mock-e2e.sh` (a fresh mock API and Vite for each run), narrowed by `-g`, `--retries=0`, one worker. The author's tree was not edited; the servers were stopped after each run.

## Break

The Members page saves a member's category access as the deployment's: the request names no workspace.

```diff
diff --git a/voc-datalake/frontend/src/api/categoryAccessApi.ts b/voc-datalake/frontend/src/api/categoryAccessApi.ts
--- a/voc-datalake/frontend/src/api/categoryAccessApi.ts
+++ b/voc-datalake/frontend/src/api/categoryAccessApi.ts
@@ -201,5 +201,5 @@
     normalizeUserGrant(await fetchApi<unknown>(`/users/${encodeURIComponent(username)}/category-access`, { method: 'GET' }, scope)),
 
   saveUserGrant: async (username: string, grant: CategoryScope, sourceGrant?: SourceGrant, scope: HeaderScope = 'deployment'): Promise<UserCategoryGrant> =>
-    normalizeUserGrant(await fetchApi<unknown>(`/users/${encodeURIComponent(username)}/category-access`, put(grantBody(grant, sourceGrant)), scope)),
-}
+    normalizeUserGrant(await fetchApi<unknown>(`/users/${encodeURIComponent(username)}/category-access`, put(grantBody(grant, sourceGrant)), 'deployment')),  // voc-eval break
+}
```

## Red

```
[1/1] [admin] › tests/workspace-category-access.spec.ts:70:3 › Members → Category access › a workspace admin limits a member to one category in the workspace
  1) [admin] › tests/workspace-category-access.spec.ts:70:3 › Members → Category access › a workspace admin limits a member to one category in the workspace
    expect(received).toEqual(expected) // deep equality
    + Received  + 3
    + Array [
    +   "Error: expect(received).toBe(expected) // Object.is equality",
    + ]
      115 | export async function assertStep(page: Page, role: Role, step: string, action: (recorder: StepRecorder) => Promise<void>): Promise<void> {
      116 |   const { record, problems } = await runStep({ page, role, theme: 'dark', step, action })
    > 117 |   expect(problems, `${step}: ${record.screenshot ?? ''}`).toEqual([])
      118 | }
      119 |
      120 | export function site(pathname: string): string {
  1 failed
    [admin] › tests/workspace-category-access.spec.ts:70:3 › Members → Category access › a workspace admin limits a member to one category in the workspace
```

The spec's own assertion failed (the request's `x-workspace-id` header), shown above.

## Green

Three runs on the tree as it is (the break restored from a byte copy, compared equal), each on a fresh mock and Vite,
with no retry:

```
[1/1] [admin] › tests/workspace-category-access.spec.ts:70:3 › Members → Category access › a workspace admin limits a member to one category in the workspace
  1 passed (3.7s)
```

```
[1/1] [admin] › tests/workspace-category-access.spec.ts:70:3 › Members → Category access › a workspace admin limits a member to one category in the workspace
  1 passed (3.9s)
```

```
[1/1] [admin] › tests/workspace-category-access.spec.ts:70:3 › Members → Category access › a workspace admin limits a member to one category in the workspace
  1 passed (3.7s)
```

## Reasons

- **tests_item**: the spec opens Vic Viewer's Category access on Acme's Members page, reads the note that the access applies in Acme only, limits Vic to one category and saves: the PUT names Acme in `X-Workspace-Id`, the page says it saved, and the dialog closes.
- **real_path**: the real app (Vite over the scratch frontend) against the dev mock's fictional workspaces, driven
  through the page; what it asserts is the app's own (its dialogs, its requests, its notices).
- **fails_on_break**: with the break above the save names no workspace, and the spec fails at its own check of the request's header.
- **not_tautology**: the names, ids and sentences are the spec's literals and the mock's seed; what was saved is read
  back from the mock.
- **stable_3x**: three green runs with `--retries=0`.
- **runs_in_gate**: a spec in the mock run's list (e2e/lib/mock-specs.ts), named by `-g`, run alone on its own fresh
  mock; its skips (not the mock, not the admin) did not fire.
- **Judged** by voc-eval/248 on voc-lead's train 28 as 7.458.00 (at f8fa1920e, tree fd6b0120; staged tree 7b4f5c9c), taken
  with voc-eval3's agreement: the Break, Red and Green above are this run's.
