---
item: 7.515.00
test: voc-datalake/frontend/src/pages/Board/boardHost.test.ts::boardHostFor > names the workspace on every call of a workspace's host, its cache and paths its own (filing open since 7.557.00)
digest: 572d67cf0234b4e7c6df30c4f0eaf4aab5f26b0b9f8d9707c1af91b27eb8133e
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g
sha: 36dd9f74d1622ad2eceebeec74b20ace646a0230
tree: cf4895b7ce939abe50d5cc610e1efd2a7e0a7352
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Board/boardHost.test.ts -t '^boardHostFor > names the workspace on every call of a workspace'"'"'s host, its cache and paths its own \(filing open since 7\.557\.00\)$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run
changes), from the root of my scratch tree at 36dd9f74d (the same code as voc-mp-work's HEAD).

## Break

In `voc-datalake/frontend/src/pages/Board/boardHost.ts`, `const headers: Record<string, string> = workspace === undefined ? {} : { [BOARD_WORKSPACE_HEADER]: workspace }` became `const headers: Record<string, string> = {}  // voc-eval3 break`. In my scratch tree at train 49's freeze (36dd9f74d, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/frontend/src/pages/Board/boardHost.ts b/voc-datalake/frontend/src/pages/Board/boardHost.ts
index bd986c841..b5d1cb11a 100644
--- a/voc-datalake/frontend/src/pages/Board/boardHost.ts
+++ b/voc-datalake/frontend/src/pages/Board/boardHost.ts
@@ -196,7 +196,7 @@ function cachePartition(workspace?: string): BoardHost['session'] {
  * edit their own there as on the deployment's boards (7.557.00, the owner's F3).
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
 × src/pages/Board/boardHost.test.ts > boardHostFor > names the workspace on every call of a workspace's host, its cache and paths its own (filing open since 7.557.00) 17ms
 Test Files  1 failed (1)
      Tests  1 failed | 72 skipped (73)
 FAIL  src/pages/Board/boardHost.test.ts > boardHostFor > names the workspace on every call of a workspace's host, its cache and paths its own (filing open since 7.557.00)
AssertionError: expected [ null, null ] to strictly equal [ 'northwind-labs', 'northwind-labs' ]
```

## Green

Three runs after restoring the file (byte-equal), one at a time.

```
 ✓ src/pages/Board/boardHost.test.ts > boardHostFor > names the workspace on every call of a workspace's host, its cache and paths its own (filing open since 7.557.00) 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 72 skipped (73)
```

```
 ✓ src/pages/Board/boardHost.test.ts > boardHostFor > names the workspace on every call of a workspace's host, its cache and paths its own (filing open since 7.557.00) 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 72 skipped (73)
```

```
 ✓ src/pages/Board/boardHost.test.ts > boardHostFor > names the workspace on every call of a workspace's host, its cache and paths its own (filing open since 7.557.00) 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 72 skipped (73)
```

## Reasons

A workspace's board host names its workspace on every call (the header). Real path: the board host's own fetch wrapper over a stubbed fetch (the network edge only). Not a tautology: the header and the paths are the test's literals. Red on this break at its own expect (an AssertionError); green 3/3 after the restore. Pre-judged GO by me on its commit (voc-mp-g's 7.588.00, c03fe03c2; voc-lead.md 14:3x), its break run again here at the freeze.
