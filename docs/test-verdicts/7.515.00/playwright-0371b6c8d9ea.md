---
item: 7.515.00
test: voc-datalake/frontend/e2e/tests/boards-public-workspace.spec.ts::a workspace's public board (/board/<workspace>/<board>) > a board-session visitor reads the workspace board, filing closed; an unknown workspace is not found
digest: 99a5d5b7f08de1a6717c1a11264ea417ea31a66a94f5ad8f10a22408fac734bc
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

3h, the feedback boards' workspace form, B3c-2 (D1 (a); on 7.514.00): a workspace's public board page, /board/{workspace slug}/{board slug}.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/boards-public-workspace.spec.ts -g '(^| )a workspace'"'"'s public board \(\/board\/<workspace>\/<board>\) a board-session visitor reads the workspace board, filing closed; an unknown workspace is not found$'
```

Run on the dev mock of my scratch tree, through the repository's own `scripts/mock-e2e.sh` (a fresh mock and Vite each
run; its Playwright command this one, from the repository root, with the mock's ports in `E2E_SITE`/`E2E_API`, and
`--reporter=line --retries=0` appended: no retry; the switched pass runs nothing). In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

## Break

In `voc-datalake/frontend/src/pages/Board/boardHost.ts`, `const headers: Record<string, string> = workspace === undefined ? {} : { [BOARD_WORKSPACE_HEADER]: workspace }` became `const headers: Record<string, string> = {}  // voc-eval3 break`: a workspace's host names no workspace, so the page reads the deployment's boards.

```diff
diff --git a/voc-datalake/frontend/src/pages/Board/boardHost.ts b/voc-datalake/frontend/src/pages/Board/boardHost.ts
index daa5da0de..177a92aac 100644
--- a/voc-datalake/frontend/src/pages/Board/boardHost.ts
+++ b/voc-datalake/frontend/src/pages/Board/boardHost.ts
@@ -196,7 +196,7 @@ function cachePartition(workspace?: string): BoardHost['session'] {
  * (the API answers every write 400 `not_per_workspace_yet` until the owner opens it).
  */
 export function boardHostFor(auth: BoardAuth, workspace?: string): BoardHost {
-  const headers: Record<string, string> = workspace === undefined ? {} : { [BOARD_WORKSPACE_HEADER]: workspace }
+  const headers: Record<string, string> = {}  // voc-eval3 break
   const transport = boardTransport((forceRefresh) => auth.getIdToken(forceRefresh), headers)
   const guarded: FetchApi = async <T>(endpoint: string, options?: RequestInit): Promise<T> => {
     try {
```

## Red

```
1) [admin] › voc-datalake/frontend/e2e/tests/boards-public-workspace.spec.ts:93:3 › a workspace's public board (/board/<workspace>/<board>) › a board-session visitor reads the workspace board, filing closed; an unknown workspace is not found 

    Error: bpw-01-board: <out>/pw-red/screens/user-dark-bpw-01-board.png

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
        at <scratch>/voc-datalake/frontend/e2e/tests/boards-public-workspace.spec.ts:98:7

    Error Context: ../../../..<out>/pw-red/artifacts/boards-public-workspace-a--9af05-nown-workspace-is-not-found-admin/error-context.md

    attachment #2: trace (application/zip) ─────────────────────────────────────────────────────────
    ../../../..<out>/pw-red/artifacts/boards-public-workspace-a--9af05-nown-workspace-is-not-found-admin/trace.zip
    Usage:

        npx playwright show-trace ../../../..<out>/pw-red/artifacts/boards-public-workspace-a--9af05-nown-workspace-is-not-found-admin/trace.zip

    ────────────────────────────────────────────────────────────────────────────────────────────────


  1 failed
    [admin] › voc-datalake/frontend/e2e/tests/boards-public-workspace.spec.ts:93:3 › a workspace's public board (/board/<workspace>/<board>) › a board-session visitor reads the workspace board, filing closed; an unknown workspace is not found
```

## Green

Three runs after restoring the file (byte-equal), one at a time.

```
[1/1] [admin] › voc-datalake/frontend/e2e/tests/boards-public-workspace.spec.ts:93:3 › a workspace's public board (/board/<workspace>/<board>) › a board-session visitor reads the workspace board, filing closed; an unknown workspace is not found
  1 passed (5.9s)
```

```
[1/1] [admin] › voc-datalake/frontend/e2e/tests/boards-public-workspace.spec.ts:93:3 › a workspace's public board (/board/<workspace>/<board>) › a board-session visitor reads the workspace board, filing closed; an unknown workspace is not found
  1 passed (6.1s)
```

```
[1/1] [admin] › voc-datalake/frontend/e2e/tests/boards-public-workspace.spec.ts:93:3 › a workspace's public board (/board/<workspace>/<board>) › a board-session visitor reads the workspace board, filing closed; an unknown workspace is not found
  1 passed (6.0s)
```

## Reasons

A board-session visitor opens `/board/northwind-labs/product-ideas` on the dev mock: the workspace's board and its request, filing closed (the notice, no New request, no +1 in the dialog), every board call naming the workspace (`X-Board-Workspace`); an unknown workspace is not found, linking to `/board`. Real path: the built web app in a browser against the dev mock's boards (mock-boards.js), only the board session stored and Cognito blocked; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures. Red on this break at its own step's assertion; green 3/3 after the restore. Pre-judged by another evaluator on the helper's own patch; this break is mine. Run in full a second time: in the first judgment the third green run never booted the page: all 16 of its module loads failed with net::ERR_NETWORK_CHANGED (the host network changing under Chromium; the screenshot blank, Vite ready and answering), so that judgment was not kept; this one is red, then green 3/3 again.
