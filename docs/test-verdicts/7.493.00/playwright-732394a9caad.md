---
item: 7.493.00
test: voc-datalake/frontend/e2e/tests/boards-workspace.spec.ts::feedback boards in a workspace > a workspace's board is its own; the deployment's list does not show it
digest: 1af4eb809b08c175a294721ed1fc0bdb020b468ce6f9280624e3af96e9ba49eb
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 418943abe
tree: f3ee30ba10b1e049c94ba42b1178cd2fe9b64d9b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A workspace's board requests are enriched in that workspace, and its Insights tab offers the admin's Enrich there.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/boards-workspace.spec.ts -g '(^| )feedback boards in a workspace a workspace'"'"'s board is its own; the deployment'"'"'s list does not show it$'
```

Run on the dev mock of a scratch tree whose `voc-datalake/frontend` and `scripts` were made equal to train 33's frozen tip (the `tree` above), with its staged landing fix (tree 1dfa6384) overlaid, through the repository's own `scripts/mock-e2e.sh` (a fresh mock API and Vite for each run), narrowed by `-g`, `--retries=0`, one worker. The author's tree was not edited; the servers were stopped after each run.

## Break

In a workspace the board admin's Enrich is hidden on the Insights tab.

```diff
diff --git a/voc-datalake/frontend/src/pages/FeatureRequests/FeatureRequests.tsx b/voc-datalake/frontend/src/pages/FeatureRequests/FeatureRequests.tsx
--- a/voc-datalake/frontend/src/pages/FeatureRequests/FeatureRequests.tsx
+++ b/voc-datalake/frontend/src/pages/FeatureRequests/FeatureRequests.tsx
@@ -57,7 +57,7 @@
 function Boards() {
   const { t } = useTranslation('featureRequests')
   const query = useBoardList()
-  const isAdmin = useConfiguresBoards(query.data?.viewer)
+  const isAdmin = useConfiguresBoards(query.data?.viewer) && !window.location.pathname.startsWith('/workspace/') // voc-eval break
   const [tab, setTab] = usePageTab()
   return (
     <>
```

## Red

```
[1/1] [admin] › tests/boards-workspace.spec.ts:76:3 › feedback boards in a workspace › a workspace's board is its own; the deployment's list does not show it
  1) [admin] › tests/boards-workspace.spec.ts:76:3 › feedback boards in a workspace › a workspace's board is its own; the deployment's list does not show it
    expect(received).toEqual(expected) // deep equality
    + Received  + 3
    + Array [
    +   "Error: expect(locator).toBeVisible() failed",
    + ]
      115 | export async function assertStep(page: Page, role: Role, step: string, action: (recorder: StepRecorder) => Promise<void>): Promise<void> {
      116 |   const { record, problems } = await runStep({ page, role, theme: 'dark', step, action })
    > 117 |   expect(problems, `${step}: ${record.screenshot ?? ''}`).toEqual([])
      118 | }
      119 |
      120 | export function site(pathname: string): string {
  1 failed
    [admin] › tests/boards-workspace.spec.ts:76:3 › feedback boards in a workspace › a workspace's board is its own; the deployment's list does not show it
```

The spec's own assertion failed (the step's `toBeVisible` on Enrich), shown above.

## Green

Three runs on the tree as it is (the break restored from a byte copy, compared equal), each on a fresh mock and Vite,
with no retry:

```
[1/1] [admin] › tests/boards-workspace.spec.ts:76:3 › feedback boards in a workspace › a workspace's board is its own; the deployment's list does not show it
  1 passed (11.0s)
```

```
[1/1] [admin] › tests/boards-workspace.spec.ts:76:3 › feedback boards in a workspace › a workspace's board is its own; the deployment's list does not show it
  1 passed (11.5s)
```

```
[1/1] [admin] › tests/boards-workspace.spec.ts:76:3 › feedback boards in a workspace › a workspace's board is its own; the deployment's list does not show it
  1 passed (11.0s)
```

## Reasons

- **tests_item**: the spec makes a board in a workspace and opens it there: the board is its own, its Insights tab reads the workspace's own requests with the admin's Enrich, and the deployment's board list does not show it.
- **real_path**: the real app (Vite over the scratch frontend) against the dev mock's fictional workspaces, driven
  through the page; what it asserts is the app's own (its dialogs, its requests, its notices).
- **fails_on_break**: with the break above the spec fails at its own step's `toBeVisible` (Enrich hidden in the workspace).
- **not_tautology**: the names, ids and sentences are the spec's literals and the mock's seed; what was saved is read
  back from the mock.
- **stable_3x**: three green runs with `--retries=0`.
- **runs_in_gate**: a spec in the mock run's list (e2e/lib/mock-specs.ts), named by `-g`, run alone on its own fresh
  mock; its skips (not the mock, not the admin) did not fire.
- **Judged** by voc-eval/248 on voc-lead's train 33 as 7.493.00 (at 418943abe, tree f3ee30ba; staged tree 1dfa6384), the Break, Red and Green above are this run's.
