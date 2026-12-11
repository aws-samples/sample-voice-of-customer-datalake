---
item: 7.493.00
test: voc-datalake/frontend/e2e/tests/boards-workspace.spec.ts::feedback boards in a workspace > a workspace's board is its own; the deployment's list does not show it
digest: 36379031c9fcba6b2c7b2b28f632f7a173d1bdc00aad12d1c19ecdd718929e7c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 7bbe541a2
tree: 4f6aa2cb36c470314b848f34248af0b4ae202b96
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

Run on the dev mock of my scratch tree, through the repository's own `scripts/mock-e2e.sh` (a fresh mock and Vite each
run; its Playwright command this one, from the repository root, with the mock's ports in `E2E_SITE`/`E2E_API`, and
`--reporter=line --retries=0` appended: no retry; the switched pass runs nothing). At train 37's landing commit (16f6402a9, voc-mp-work's HEAD), on voc-eval's own Break of this verdict (418943abe), its line unchanged.

## Break

In a workspace the board admin's Enrich is hidden on the Insights tab.

```diff
diff --git a/voc-datalake/frontend/src/pages/FeatureRequests/FeatureRequests.tsx b/voc-datalake/frontend/src/pages/FeatureRequests/FeatureRequests.tsx
index dbb6c4235..16ae3509c 100644
--- a/voc-datalake/frontend/src/pages/FeatureRequests/FeatureRequests.tsx
+++ b/voc-datalake/frontend/src/pages/FeatureRequests/FeatureRequests.tsx
@@ -57,7 +57,7 @@ function PageTabs({ active, onChange }: Readonly<{ active: PageTab; onChange: (t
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
[1/1] [admin] › tests/boards-workspace.spec.ts:77:3 › feedback boards in a workspace › a workspace's board is its own; the deployment's list does not show it
  1) [admin] › tests/boards-workspace.spec.ts:77:3 › feedback boards in a workspace › a workspace's board is its own; the deployment's list does not show it 
    Error: bw-03-acme-insights: <out>/screens/admin-dark-bw-03-acme-insights.png
    expect(received).toEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    +   "Error: expect(locator).toBeVisible() failed",
      115 | export async function assertStep(page: Page, role: Role, step: string, action: (recorder: StepRecorder) => Promise<void>): Promise<void> {
      116 |   const { record, problems } = await runStep({ page, role, theme: 'dark', step, action })
    > 117 |   expect(problems, `${step}: ${record.screenshot ?? ''}`).toEqual([])
      118 | }
      119 |
      120 | export function site(pathname: string): string {
    Error Context: ../../../../../../..<out>/artifacts/boards-workspace-feedback--a260c-ent-s-list-does-not-show-it-admin/error-context.md
    Error Context: ../../../../../../..<out>/artifacts/boards-workspace-feedback--a260c-ent-s-list-does-not-show-it-admin/error-context.md
  1 failed
    [admin] › tests/boards-workspace.spec.ts:77:3 › feedback boards in a workspace › a workspace's board is its own; the deployment's list does not show it 
```

The spec's own assertion failed, shown above.

## Green

Three runs on the tree as it is (the break restored from a byte copy, compared equal), each on a fresh mock and Vite, with no retry:

```
[1/1] [admin] › tests/boards-workspace.spec.ts:77:3 › feedback boards in a workspace › a workspace's board is its own; the deployment's list does not show it
  1 passed (11.1s)
```

```
[1/1] [admin] › tests/boards-workspace.spec.ts:77:3 › feedback boards in a workspace › a workspace's board is its own; the deployment's list does not show it
  1 passed (11.0s)
```

```
[1/1] [admin] › tests/boards-workspace.spec.ts:77:3 › feedback boards in a workspace › a workspace's board is its own; the deployment's list does not show it
  1 passed (11.0s)
```

## Reasons

- **tests_item**: the spec makes a board in a workspace and opens it there: the board is its own, its Insights tab reads the workspace's own requests with the admin's Enrich, and the deployment's board list does not show it.
- **real_path**: the real app (Vite over the scratch frontend) against the dev mock's fictional workspaces, driven
  through the page; what it asserts is the app's own (its dialogs, its requests, its notices).
- **fails_on_break**: with the break above the spec fails at its own step's `toBeVisible` (Enrich hidden in the workspace).
- **not_tautology**: the names, ids and sentences are the spec's literals and the mock's seed; what was saved is read
  back from the mock.
- **stable_3x**: three green runs with `--retries=0`. An earlier attempt at this sha had the third of its three greens fail at a step's screenshot assertion, on the same machine under other jobs' load; this attempt's red and three greens are the ones above, all on fresh mocks. A flake to watch, said here, not hidden.
- **runs_in_gate**: a spec in the mock run's list (e2e/lib/mock-specs.ts), named by `-g`, run alone on its own fresh
  mock; its skips (not the mock, not the admin) did not fire.

Re-recorded by voc-eval3/1 at train 37's landing commit (16f6402a9), taken for voc-eval (voc-lead's 19:0x: train 37's moved entries are voc-eval3's): 7.515.00 changed the test on purpose (the acme card now offers acme's own share link, `/board/acme/{slug}`, and the board's `share_url` is checked); the rule this item holds and its Break are unchanged, red again on it and green 3/3.
- **Judged again** by voc-eval2/1 on tree 4f6aa2cb at 7bbe541a2 (7.557.00's board writes moved its digest): the Break above, applied again, and its Red and Green are that run's, on the dev mock of a scratch tree equal to 7bbe541a2.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 7bbe541a2) as 7.493.00, taken for voc-eval (the Mac's 09:21: train 47's last records): a later carry edited this test's file or its chain, which moved its digest.
