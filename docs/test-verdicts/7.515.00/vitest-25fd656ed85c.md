---
item: 7.515.00
test: voc-datalake/frontend/src/pages/Board/boardHost.test.ts::boardHostFor > names the workspace on every call of a workspace's host, its cache and paths its own, filing closed
digest: 2dd760d90f513111bd6d85cca5b459ffa3f2853f6f3e1a3a0849aad9618088c7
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

3h, the feedback boards' workspace form, B3c-2 (D1 (a); on 7.514.00): a workspace's public board page, /board/{workspace slug}/{board slug}.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Board/boardHost.test.ts -t '^boardHostFor > names the workspace on every call of a workspace'"'"'s host, its cache and paths its own, filing closed$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run
changes), from the root of my scratch tree at 16f6402a9 (the same code as voc-mp-work's HEAD).

## Break

In `voc-datalake/frontend/src/pages/Board/boardHost.ts`, `const headers: Record<string, string> = workspace === undefined ? {} : { [BOARD_WORKSPACE_HEADER]: workspace }` became `const headers: Record<string, string> = {}  // voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte. (Refitted at train 47's last records, 7bbe541a2: the same changed line, the comment above it, which 7.557.00 reworded, left out of the context.)

```diff
diff --git a/voc-datalake/frontend/src/pages/Board/boardHost.ts b/voc-datalake/frontend/src/pages/Board/boardHost.ts
index daa5da0de..177a92aac 100644
--- a/voc-datalake/frontend/src/pages/Board/boardHost.ts
+++ b/voc-datalake/frontend/src/pages/Board/boardHost.ts
@@ -1,1 +1,1 @@
-  const headers: Record<string, string> = workspace === undefined ? {} : { [BOARD_WORKSPACE_HEADER]: workspace }
+  const headers: Record<string, string> = {}  // voc-eval3 break
   const transport = boardTransport((forceRefresh) => auth.getIdToken(forceRefresh), headers)
   const guarded: FetchApi = async <T>(endpoint: string, options?: RequestInit): Promise<T> => {
```

## Red

```
   → expected [ null, null ] to strictly equal [ 'northwind-labs', 'northwind-labs' ]
 FAIL  src/pages/Board/boardHost.test.ts > boardHostFor > names the workspace on every call of a workspace's host, its cache and paths its own, filing closed
AssertionError: expected [ null, null ] to strictly equal [ 'northwind-labs', 'northwind-labs' ]
- Expected
+ Received
    193|     expect(host).toStrictEqual({ api: host.api, basePath: '/board/nort…
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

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
- **Judged again** by voc-eval2/1 on tree 4f6aa2cb at 7bbe541a2 (7.557.00's board writes moved its digest): the Break above, applied again, and its Red and Green are that run's, in a scratch tree equal to 7bbe541a2.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 7bbe541a2) as 7.515.00, taken for voc-eval (the Mac's 09:21: train 47's last records): a later carry edited this test's file or its chain, which moved its digest.
