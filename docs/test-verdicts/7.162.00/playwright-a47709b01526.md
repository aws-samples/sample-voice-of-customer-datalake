---
item: 7.162.00
test: voc-datalake/frontend/e2e/tests/workspace-admin.spec.ts::workspace administration > a platform admin creates a workspace at the address suggested from its name
digest: 2698316bf8109910f703adaef12be04d2eb567a77696faa902d15da835b6ef5a
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-b/author
sha: 2038bc33e
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---
## Item

A platform admin types a workspace's name in Create a workspace, with the slug field empty. The form shows the
suggested address, and "Use it" fills the field and puts the focus there. Create then makes the workspace at that
address, and Enter takes the admin to `/workspace/<suggested>/`.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/workspace-admin.spec.ts -g '(^| )workspace administration a platform admin creates a workspace at the address suggested from its name$'
```

Run on the dev mock of a scratch tree: 4dc79ff10 plus the change's staged web-app files, each checked byte-equal
with `cmp` (as in this item's vitest verdict). It used this evaluator's port pair:
- the mock API: `PORT=3422 node mock-server.js`;
- the app: `VITE_ENABLE_WORKSPACE_DELETE=true VITE_API_ENDPOINT=http://localhost:3422 npx vite --host 127.0.0.1 --port 5422 --strictPort`;
- the tests: `E2E_MOCK=1 E2E_SITE=http://localhost:5422 E2E_API=http://localhost:3422 E2E_OUT=<tmp>` and the brief's
  spec and `-g`.

All three ran from the scratch tree's `voc-datalake/frontend` and its `e2e`. The servers were stopped afterwards.

## Break

In the page, "Use it" no longer moves the focus to the field it filled, in the scratch tree:.

```diff
diff --git a/voc-datalake/frontend/src/pages/Settings/CreateWorkspaceForm.tsx b/voc-datalake/frontend/src/pages/Settings/CreateWorkspaceForm.tsx
--- a/voc-datalake/frontend/src/pages/Settings/CreateWorkspaceForm.tsx
+++ b/voc-datalake/frontend/src/pages/Settings/CreateWorkspaceForm.tsx
@@ -88,7 +88,6 @@
   const takeSuggestion = (address: string) => {
     setSlug(address)
     // The button goes with the suggestion; the field it filled takes the focus.
-    slugRef.current?.focus()
   }
 
   const nameInvalid = shown.includes('name')
```

## Red

```
[1/1] [admin] › tests/workspace-admin.spec.ts:200:3 › workspace administration › a platform admin creates a workspace at the address suggested from its name
  1) [admin] › tests/workspace-admin.spec.ts:200:3 › workspace administration › a platform admin creates a workspace at the address suggested from its name
    Error: workspace-admin-01b-suggested-slug: <out>/red/screens/admin-dark-workspace-admin-01b-suggested-slug.png
    expect(received).toEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    - Array []
    + Array [
    +   "Error: expect(locator).toBeFocused() failed",
    + ]
      115 | export async function assertStep(page: Page, role: Role, step: string, action: (recorder: StepRecorder) => Promise<void>): Promise<void> {
      116 |   const { record, problems } = await runStep({ page, role, theme: 'dark', step, action })
    > 117 |   expect(problems, `${step}: ${record.screenshot ?? ''}`).toEqual([])
      118 | }
      119 |
      120 | export function site(pathname: string): string {
  1 failed
    [admin] › tests/workspace-admin.spec.ts:200:3 › workspace administration › a platform admin creates a workspace at the address suggested from its name
```

## Green

After `CreateWorkspaceForm.tsx` was copied back and compared byte-identical, three runs, each on a fresh mock and Vite, with no retry:

```
[1/1] [admin] › tests/workspace-admin.spec.ts:200:3 › workspace administration › a platform admin creates a workspace at the address suggested from its name
  1 passed (4.6s)
```

```
[1/1] [admin] › tests/workspace-admin.spec.ts:200:3 › workspace administration › a platform admin creates a workspace at the address suggested from its name
  1 passed (4.5s)
```

```
[1/1] [admin] › tests/workspace-admin.spec.ts:200:3 › workspace administration › a platform admin creates a workspace at the address suggested from its name
  1 passed (4.8s)
```

## Reasons

- **tests_item**: it drives the flow the item gives an admin. It types the name, then finds "Use it" by its role
  and exact name with the suggestion as its description. That is the WCAG 2.5.3 fix: the visible label is the
  accessible name, and the address is the description. It clicks it, and checks:
  - the field holds the suggested address and has the focus;
  - Create says "Created … You are its admin.";
  - Enter lands on `/workspace/cafe-field-ops/`.
- **real_path**: the real built web app runs in a browser against the dev mock API, the mock being the gate's e2e
  edge for the platform routes.
- **fails_on_break**: without the focus move, the step's own `toBeFocused` assertion fails, and the step reports
  it.
- **not_tautology**: the name, the address and the words are the spec's literals.
- **stable_3x**: three green runs, 1 passed each, with no flaky or retry count. The waits are Playwright's own
  locator assertions and `waitForURL`, not sleeps.
- **runs_in_gate**: a test in the mock run's spec list, named exactly by `-g`. Its conditional skip did not fire on
  the mock.
- **Judged again** by voc-eval/53 on voc-lead's carry (tree f7237da3, recorded at 9254e55a0, on origin; the first record sat at 4dc79ff10, which is not): the same break, red at the field's focus check (`toBeFocused`), then green 3/3 (2.7, 2.5, 2.6 s; totals 3.2, 3.1, 3.1 s), with the brief's exact mock commands and a fresh mock each run.
- **Judged again** by voc-eval/67 on voc-lead's carry of 7.170.00 (tree 804db9ff, at 521b43e37; the spec or a file it imports moved, so its digest did): the same break, red at toBeFocused (17.2s), then green 3/3 (2.6 s, 2.5 s, 2.6 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/88 on voc-lead's carry of 7.158.00 as 7.182.00 (env.ts's MOCK_SPEC_NAMES merged with both names; tree 3b498d62, at b8936e74e; the spec or a file it imports moved, so its digest did): the same break, red at toBeFocused (17.2s), then green 3/3 (2.6 s, 2.5 s, 2.5 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/95 on voc-lead's carry of 7.188.00 onto 7.186.00 (env.ts's MOCK_SPEC_NAMES merged with both names; tree 1932f7f5, at a6f0f548a; the spec or a file it imports moved, so its digest did): the same break, red at toBeFocused (17.4s), then green 3/3 (2.8 s, 3.1 s, 3.2 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/111 on voc-lead's carry of 7.175.00 as 7.210.00 (env.ts's MOCK_SPEC_NAMES merged with both names; tree 881b4473, at c86d8cde6; the spec or a file it imports moved, so its digest did): the same break, red at toBeFocused (17.3s), then green 3/3 (3.2 s, 3.3 s, 3.2 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/113 on voc-lead's carry of 7.177.00 as 7.212.00 (env.ts's MOCK_SPEC_NAMES gains knowledge-reject; tree bf2cfac6, at 560b1667f; the spec or a file it imports moved, so its digest did): the same break, red at toBeFocused (17.2s), then green 3/3 (2.9 s, 2.5 s, 2.6 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/123 on voc-lead's carry of voc-mp-e's 9f776afc6 as 7.217.01 (MOCK_SPEC_NAMES moved out of env.ts into e2e/lib/mock-specs.ts, which no digest reads; env.ts changed once, so the spec's digest did; tree 862d772b, at e60e59184): the same break, red at toBeFocused (17.3s), then green 3/3 (2.7s, 2.7s, 3.0s), with the brief's mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/248 on voc-lead's train 7.614.00's first commit (at 227b080bb, tree fac0c80e): train 7.614.00's first commit edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.614.00's first commit (at 227b080bb, tree fac0c80e): train 7.614.00's first commit edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold. Recorded again at 83d086ada with voc-mp-d's 3a7aede7a and b94df5d6a in the tree (the e2e's shared signInAsMockCaller and the jscpd helpers moved its digest; both test-only, pre-judged GO): the same break.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
