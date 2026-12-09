---
item: 7.515.00
test: voc-datalake/frontend/src/pages/Board/Board.test.tsx::a workspace's public boards (/board/<workspace>/<board>) > opens the remembered workspace's board when the emailed link (email + code only) signs in
digest: bef7bdbff8926180e33991f1889214585e617205ef7b97638b4e6f126adc641f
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Board/Board.test.tsx -t '^a workspace'"'"'s public boards \(\/board\/<workspace>\/<board>\) > opens the remembered workspace'"'"'s board when the emailed link \(email \+ code only\) signs in$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run
changes), from the root of my scratch tree at 16f6402a9 (the same code as voc-mp-work's HEAD).

## Break

In `voc-datalake/frontend/src/pages/Board/boardHost.ts`, `return workspace !== undefined && isWorkspaceSlug(workspace) ? { kind: 'board', workspace, board } : { kind: 'board', board }` became `return workspace === 'never' ? { kind: 'board', workspace, board } : { kind: 'board', board }  // voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/frontend/src/pages/Board/boardHost.ts b/voc-datalake/frontend/src/pages/Board/boardHost.ts
index daa5da0de..5c83e3005 100644
--- a/voc-datalake/frontend/src/pages/Board/boardHost.ts
+++ b/voc-datalake/frontend/src/pages/Board/boardHost.ts
@@ -153,7 +153,7 @@ function rememberedPlace(remembered: RememberedPlace | undefined): BoardPlace |
   const board = remembered?.board
   if (!isBoardSlug(board)) return null
   const workspace = remembered?.workspace
-  return workspace !== undefined && isWorkspaceSlug(workspace) ? { kind: 'board', workspace, board } : { kind: 'board', board }
+  return workspace === 'never' ? { kind: 'board', workspace, board } : { kind: 'board', board }  // voc-eval3 break
 }
 
 /**
```

## Red

```
 × src/pages/Board/Board.test.tsx > a workspace's public boards (/board/<workspace>/<board>) > opens the remembered workspace's board when the emailed link (email + code only) signs in 5031ms
 Test Files  1 failed (1)
      Tests  1 failed | 37 skipped (38)
 FAIL  src/pages/Board/Board.test.tsx > a workspace's public boards (/board/<workspace>/<board>) > opens the remembered workspace's board when the emailed link (email + code only) signs in
Error: expect(element).toHaveTextContent()
```

## Green

Three runs after restoring the file (byte-equal), one at a time.

```
 ✓ src/pages/Board/Board.test.tsx > a workspace's public boards (/board/<workspace>/<board>) > opens the remembered workspace's board when the emailed link (email + code only) signs in 67ms
 Test Files  1 passed (1)
      Tests  1 passed | 37 skipped (38)
```

```
 ✓ src/pages/Board/Board.test.tsx > a workspace's public boards (/board/<workspace>/<board>) > opens the remembered workspace's board when the emailed link (email + code only) signs in 67ms
 Test Files  1 passed (1)
      Tests  1 passed | 37 skipped (38)
```

```
 ✓ src/pages/Board/Board.test.tsx > a workspace's public boards (/board/<workspace>/<board>) > opens the remembered workspace's board when the emailed link (email + code only) signs in 69ms
 Test Files  1 passed (1)
      Tests  1 passed | 37 skipped (38)
```

## Reasons

The emailed link (email and code only) lands on the board and workspace the pending sign-in kept. Real path: the web app's own pages, host and sign-in service (pages/Board, services/boardAuth.ts), rendered with the app's providers over the boards' fake API and a stubbed fetch or Cognito; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures. Red on this break at its own assertion; green 3/3 after the restore. Pre-judged by another evaluator on the helper's own patch; this break is mine.
