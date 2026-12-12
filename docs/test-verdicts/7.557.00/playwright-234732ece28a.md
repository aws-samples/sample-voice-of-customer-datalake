---
item: 7.557.00
test: voc-datalake/frontend/e2e/tests/boards-public-workspace.spec.ts::a workspace's public board (/board/<workspace>/<board>) > a board-session visitor reads the workspace board, with New request and +1; an unknown workspace is not found
digest: 279370d40e396794a1988832b497360edf1b022ab035bfe16cd7ef73a7f0f8f0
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

A workspace's feedback boards take writes (7.557.00, voc-mp-g, the owner's F3 (a) and viewers (a)): on a workspace's
public board page a board-session visitor reads the board with New request and +1 (no "filing closed" notice), every
call naming the workspace, and an unknown workspace is not found.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/boards-public-workspace.spec.ts -g '(^| )a workspace'"'"'s public board \(\/board\/<workspace>\/<board>\) a board-session visitor reads the workspace board, with New request and \+1; an unknown workspace is not found$'
```

Run on the dev mock of my scratch tree, through the repository's own `scripts/mock-e2e.sh` (a fresh mock and Vite each
run; its Playwright command this one, from the repository root, with the mock's ports in `E2E_SITE`/`E2E_API`, and
`--reporter=line --retries=0` appended: no retry; the switched pass runs nothing). At train 47's 7bbe541a2 (voc-mp-work's
HEAD), in a scratch tree whose files were made equal to it.

## Break

On a workspace's host (`boardsPath` set: the public page of `/board/<workspace>`) the board's toolbar hides New request
again, as before the owner's F3. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/FeatureRequests/FeatureBoard.tsx
+++ b/voc-datalake/frontend/src/pages/FeatureRequests/FeatureBoard.tsx
@@ -1,1 +1,1 @@
-  const { t } = useTranslation('featureRequests')
-  return (
-    <>
-      {paused ? <PausedNotice /> : null}
+  const { t } = useTranslation('featureRequests')
+  const onAWorkspacesHost = useBoardHost().boardsPath !== undefined
+  return (
+    <>
+      {paused ? <PausedNotice /> : null}
@@ -1,1 +1,1 @@
-        {paused ? null : (
+        {paused || onAWorkspacesHost ? null : (
```

## Red

```
[1/1] [admin] › tests/boards-public-workspace.spec.ts:96:3 › a workspace's public board (/board/<workspace>/<board>) › a board-session visitor reads the workspace board, with New request and +1; an unknown workspace is not found
  1) [admin] › tests/boards-public-workspace.spec.ts:96:3 › a workspace's public board (/board/<workspace>/<board>) › a board-session visitor reads the workspace board, with New request and +1; an unknown workspace is not found 
    Error: bpw-01-board: <out>/screens/user-dark-bpw-01-board.png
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
    Error Context: <out>/artifacts/boards-public-workspace-a--f3d4a-nown-workspace-is-not-found-admin/error-context.md
  1 failed
    [admin] › tests/boards-public-workspace.spec.ts:96:3 › a workspace's public board (/board/<workspace>/<board>) › a board-session visitor reads the workspace board, with New request and +1; an unknown workspace is not found 
```

The spec's own assertion failed, shown above.

The spec's step runs through its helper `assertStep`, which gathers the step's failures and expects none. The one gathered is a `toBeVisible` of the first step, line 106's `expect(getByRole('button', { name: 'New request' })).toBeVisible()`: the board's toolbar hid New request. The red run's own screenshot shows the page drawn: the workspace's board, its heading and its request, and no New request, so the failure is the break's and not a page that never drew.

## Green

Three runs on the tree as it is (the break restored from a byte copy, compared equal), each on a fresh mock and Vite, with no retry:

```
[1/1] [admin] › tests/boards-public-workspace.spec.ts:96:3 › a workspace's public board (/board/<workspace>/<board>) › a board-session visitor reads the workspace board, with New request and +1; an unknown workspace is not found
  1 passed (6.5s)
```

```
[1/1] [admin] › tests/boards-public-workspace.spec.ts:96:3 › a workspace's public board (/board/<workspace>/<board>) › a board-session visitor reads the workspace board, with New request and +1; an unknown workspace is not found
  1 passed (7.7s)
```

```
[1/1] [admin] › tests/boards-public-workspace.spec.ts:96:3 › a workspace's public board (/board/<workspace>/<board>) › a board-session visitor reads the workspace board, with New request and +1; an unknown workspace is not found
  1 passed (6.3s)
```

## Reasons

- **tests_item**: the spec's first step is the item's rule on the public page: the visitor reads the workspace's board
  with New request and +1, no filing-closed notice, every call naming the workspace; then a request opens with its +1,
  and an unknown workspace is not found.
- **real_path**: the real app (Vite over the scratch frontend) against the dev mock's fictional workspaces, driven
  through the page; what it asserts is the app's own (its buttons, its dialog, its addresses, its headers).
- **fails_on_break**: with the break above the spec fails at its own step's `toBeVisible` on New request.
- **not_tautology**: the names, ids and sentences are the spec's literals and the mock's seed.
- **stable_3x**: three green runs with `--retries=0`. An earlier attempt at this sha had the second of its three greens fail at a step's screenshot assertion, on the same machine under other jobs' load; this attempt's red and three greens are the ones above, all on fresh mocks. A flake to watch, said here, not hidden.
- **runs_in_gate**: a spec in the mock run's list, named by `-g`, run alone on its own fresh mock; its skip (one role
  is enough: not the admin) did not fire for the admin role run.
- **Judged again** by voc-eval2/1 on tree ed61c830 at b9d92a780 (train 55's carry changed this spec, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
