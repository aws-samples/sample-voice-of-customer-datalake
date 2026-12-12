---
item: 7.515.00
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

3h, the feedback boards' workspace form, B3c-2 (D1 (a); on 7.514.00): a workspace's public board page, /board/{workspace slug}/{board slug}.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/boards-public-workspace.spec.ts -g '(^| )a workspace'"'"'s public board \(\/board\/<workspace>\/<board>\) a board-session visitor reads the workspace board, with New request and \+1; an unknown workspace is not found$'
```

Run on the dev mock of a scratch tree whose `voc-datalake` and `scripts` were made equal to 7bbe541a2 (the `tree`
above), through the repository's own `scripts/mock-e2e.sh` (a fresh mock API and Vite for each run), this test in its
first pass, the second (`@switched`) pass a no-op, narrowed by `-g` to it, `--retries=0`, one worker, from the scratch
tree's `e2e` folder. The author's tree was not edited; the servers were stopped after each run.

## Break

A workspace's public board page no longer names its workspace on its calls: the board host sends no
`X-Board-Workspace` header, so its reads are the deployment's, not the workspace's.

```diff
diff --git a/voc-datalake/frontend/src/pages/Board/boardHost.ts b/voc-datalake/frontend/src/pages/Board/boardHost.ts
--- a/voc-datalake/frontend/src/pages/Board/boardHost.ts
+++ b/voc-datalake/frontend/src/pages/Board/boardHost.ts
@@ -196,7 +196,7 @@
  * edit their own there as on the deployment's boards (7.557.00, the owner's F3).
  */
 export function boardHostFor(auth: BoardAuth, workspace?: string): BoardHost {
-  const headers: Record<string, string> = workspace === undefined ? {} : { [BOARD_WORKSPACE_HEADER]: workspace }
+  const headers: Record<string, string> = {}
   const transport = boardTransport((forceRefresh) => auth.getIdToken(forceRefresh), headers)
   const guarded: FetchApi = async <T>(endpoint: string, options?: RequestInit): Promise<T> => {
     try {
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

The spec's step runs through its helper `assertStep`, which gathers the step's failures and expects none. The one gathered is a `toBeVisible` of the first step, line 103's `expect(getByRole('heading', { name: BOARD.name, level: 1 })).toBeVisible()`: with no `X-Board-Workspace` header the page's reads are the deployment's, whose boards do not share this one with the visitor, so the workspace's board is not found. The red run's own screenshot shows the page drawn: its own "Board not found" card, under the boards' header and the visitor's address, so the failure is the break's and not a page that never drew.

## Green

Three runs on the tree as it is (the break restored from a byte copy, compared equal), each on a fresh mock and Vite, with no retry:

```
[1/1] [admin] › tests/boards-public-workspace.spec.ts:96:3 › a workspace's public board (/board/<workspace>/<board>) › a board-session visitor reads the workspace board, with New request and +1; an unknown workspace is not found
  1 passed (6.4s)
```

```
[1/1] [admin] › tests/boards-public-workspace.spec.ts:96:3 › a workspace's public board (/board/<workspace>/<board>) › a board-session visitor reads the workspace board, with New request and +1; an unknown workspace is not found
  1 passed (7.1s)
```

```
[1/1] [admin] › tests/boards-public-workspace.spec.ts:96:3 › a workspace's public board (/board/<workspace>/<board>) › a board-session visitor reads the workspace board, with New request and +1; an unknown workspace is not found
  1 passed (7.2s)
```

## Reasons

- **tests_item**: 7.515.00 shipped a workspace's public board page at `/board/<workspace>/<board>`, every call naming
  the workspace. The spec opens it as a board-session visitor. It checks that the board, its request, the visitor and
  New request show, that every board call carries `X-Board-Workspace` with that workspace, that the request opens at
  its own path with its +1, and that an unknown workspace is not found. Since 7.557.00 (F3) the page also offers
  New request; this case took the place of 7.515.00's "filing closed" one, whose retire record I reviewed.
- **real_path**: the real app (Vite over the scratch frontend) is driven through the page, using the app's own
  router, board host and board page. The board's answers come from the dev mock, which serves a workspace's board
  only with its header, as the server does; the server's side is pinned by the items' pytest tests.
- **fails_on_break**: with the break above, the spec fails at its own assertion in its first step.
- **not_tautology**: the board, the request and the workspace are the mock's fictional fixtures, read from the page.
  The headers are recorded from the browser's own requests, not from the code under test.
- **stable_3x**: three green runs, 1 passed each, with `--retries=0`. At train 55 this test was also seen to flake: under its break one red drew a blank page (not taken), and in a series run without writing, two of three greens failed on the unbroken tree; the series above, its red drawing the page's own "Board not found", is clean, as was the one before it.
- **runs_in_gate**: a spec in the mock run's list (e2e/lib/mock-specs.ts), named by `-g` and run alone on its own
  fresh mock. Its skip (not the mock) did not fire, and its role skip let the admin project run it.
- **Judged** by voc-eval/248 as 7.515.00 at 7bbe541a2 (tree 4f6aa2cb), as voc-lead asked once the retires were carried: the cover registered under
  7.515.00 for its retired "filing closed" case. The same case under 7.557.00 is that item's own record.
- **Judged again** by voc-eval2/1 on tree ed61c830 at b9d92a780 (train 55's carry changed this spec, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 55 (at b9d92a780) as 7.515.00, taken for voc-eval/248 (voc-eval's 10:32 split, which gave voc-eval2 this spec's moved tests): a later carry edited this test's file, which moved its digest.
