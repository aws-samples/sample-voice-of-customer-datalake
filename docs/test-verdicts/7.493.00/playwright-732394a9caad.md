---
item: 7.493.00
test: voc-datalake/frontend/e2e/tests/boards-workspace.spec.ts::feedback boards in a workspace > a workspace's board is its own; the deployment's list does not show it
digest: 506c8d872775c22cb6410e66403811e4227c3994b2eaaf7c4a6b744ffd336558
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 16f6402a9e84b40c4a311845fcc7de734bc03089
tree: dad8343324350f6ad87a1f957a6a2baf4dd2b221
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
1) [admin] › voc-datalake/frontend/e2e/tests/boards-workspace.spec.ts:76:3 › feedback boards in a workspace › a workspace's board is its own; the deployment's list does not show it 

    Error: bw-03-acme-insights: <out>/pw-red/screens/admin-dark-bw-03-acme-insights.png

    expect(received).toEqual(expected) // deep equality

    - Expected  - 1
    + Received  + 3

    - Array []
    + Array [
    +   "Error: expect(locator).toBeVisible() failed",
    + ]

       at ../lib/fixtures.ts:117

      115 | export async function assertStep(page: Page, role: Role, step: string, action: (recorder: StepRecorder) => Promise<void>): Promise<void> {
      116 |   const { record, problems } = await runStep({ page, role, theme: 'dark', step, action })
    > 117 |   expect(problems, `${step}: ${record.screenshot ?? ''}`).toEqual([])
          |                                                           ^
      118 | }
      119 |
      120 | export function site(pathname: string): string {
        at assertStep (<scratch>/voc-datalake/frontend/e2e/lib/fixtures.ts:117:59)
        at <scratch>/voc-datalake/frontend/e2e/tests/boards-workspace.spec.ts:97:5

    Error Context: ../../../..<out>/pw-red/artifacts/boards-workspace-feedback--a260c-ent-s-list-does-not-show-it-admin/error-context.md

    Error Context: ../../../..<out>/pw-red/artifacts/boards-workspace-feedback--a260c-ent-s-list-does-not-show-it-admin/error-context.md

    attachment #3: trace (application/zip) ─────────────────────────────────────────────────────────
    ../../../..<out>/pw-red/artifacts/boards-workspace-feedback--a260c-ent-s-list-does-not-show-it-admin/trace.zip
    Usage:

        npx playwright show-trace ../../../..<out>/pw-red/artifacts/boards-workspace-feedback--a260c-ent-s-list-does-not-show-it-admin/trace.zip

    ────────────────────────────────────────────────────────────────────────────────────────────────


  1 failed
```

## Green

Three runs after restoring the file (byte-equal), one at a time.

```
[1/1] [admin] › voc-datalake/frontend/e2e/tests/boards-workspace.spec.ts:76:3 › feedback boards in a workspace › a workspace's board is its own; the deployment's list does not show it
  1 passed (10.9s)
```

```
[1/1] [admin] › voc-datalake/frontend/e2e/tests/boards-workspace.spec.ts:76:3 › feedback boards in a workspace › a workspace's board is its own; the deployment's list does not show it
  1 passed (10.8s)
```

```
[1/1] [admin] › voc-datalake/frontend/e2e/tests/boards-workspace.spec.ts:76:3 › feedback boards in a workspace › a workspace's board is its own; the deployment's list does not show it
  1 passed (13.0s)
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

Re-recorded by voc-eval3/1 at train 37's landing commit (16f6402a9), taken for voc-eval (voc-lead's 19:0x: train 37's moved entries are voc-eval3's): 7.515.00 changed the test on purpose (the acme card now offers acme's own share link, `/board/acme/{slug}`, and the board's `share_url` is checked); the rule this item holds and its Break are unchanged, red again on it and green 3/3.
