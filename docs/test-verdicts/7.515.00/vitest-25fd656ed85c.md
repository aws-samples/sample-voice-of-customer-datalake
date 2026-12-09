---
item: 7.515.00
test: voc-datalake/frontend/src/pages/Board/boardHost.test.ts::boardHostFor > names the workspace on every call of a workspace's host, its cache and paths its own, filing closed
digest: 0520ae306b2cbb6751476cd47871c6dcd29e147fc224ac805673975c390b9dc4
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Board/boardHost.test.ts -t '^boardHostFor > names the workspace on every call of a workspace'"'"'s host, its cache and paths its own, filing closed$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run
changes), from the root of my scratch tree at 16f6402a9 (the same code as voc-mp-work's HEAD).

## Break

In `voc-datalake/frontend/src/pages/Board/boardHost.ts`, `const headers: Record<string, string> = workspace === undefined ? {} : { [BOARD_WORKSPACE_HEADER]: workspace }` became `const headers: Record<string, string> = {}  // voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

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
 × src/pages/Board/boardHost.test.ts > boardHostFor > names the workspace on every call of a workspace's host, its cache and paths its own, filing closed 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 72 skipped (73)
 FAIL  src/pages/Board/boardHost.test.ts > boardHostFor > names the workspace on every call of a workspace's host, its cache and paths its own, filing closed
AssertionError: expected [ null, null ] to strictly equal [ 'northwind-labs', 'northwind-labs' ]
```

## Green

Three runs after restoring the file (byte-equal), one at a time.

```
 ✓ src/pages/Board/boardHost.test.ts > boardHostFor > names the workspace on every call of a workspace's host, its cache and paths its own, filing closed 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 72 skipped (73)
```

```
 ✓ src/pages/Board/boardHost.test.ts > boardHostFor > names the workspace on every call of a workspace's host, its cache and paths its own, filing closed 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 72 skipped (73)
```

```
 ✓ src/pages/Board/boardHost.test.ts > boardHostFor > names the workspace on every call of a workspace's host, its cache and paths its own, filing closed 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 72 skipped (73)
```

## Reasons

A workspace's board host names its workspace (`X-Board-Workspace`) on every call, with the session's token, its cache partition and paths its own, filing closed. Real path: the web app's own pages, host and sign-in service (pages/Board, services/boardAuth.ts), rendered with the app's providers over the boards' fake API and a stubbed fetch or Cognito; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures. Red on this break at its own assertion; green 3/3 after the restore. Pre-judged by another evaluator on the helper's own patch; this break is mine.
