---
item: 7.515.00
test: voc-datalake/frontend/src/pages/Board/Board.test.tsx::a workspace's public boards (/board/<workspace>/<board>) > opens the remembered workspace's board when the emailed link (email + code only) signs in
digest: 0f74bc4f2972869850b0a8ee92b525f7a25ff222afcf8efdda4238062c920e7f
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
Expected element to have text content:
Received:
 FAIL  src/pages/Board/Board.test.tsx > a workspace's public boards (/board/<workspace>/<board>) > opens the remembered workspace's board when the emailed link (email + code only) signs in
Expected element to have text content:
Received:
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ src/pages/Board/Board.test.tsx > a workspace's public boards (/board/<workspace>/<board>) > opens the remembered workspace's board when the emailed link (email + code only) signs in 136ms
Test Files  1 passed (1)
Tests  1 passed | 37 skipped (38)
```

```
✓ src/pages/Board/Board.test.tsx > a workspace's public boards (/board/<workspace>/<board>) > opens the remembered workspace's board when the emailed link (email + code only) signs in 138ms
Test Files  1 passed (1)
Tests  1 passed | 37 skipped (38)
```

```
✓ src/pages/Board/Board.test.tsx > a workspace's public boards (/board/<workspace>/<board>) > opens the remembered workspace's board when the emailed link (email + code only) signs in 151ms
Test Files  1 passed (1)
Tests  1 passed | 37 skipped (38)
```

## Reasons

The emailed link (email and code only) lands on the board and workspace the pending sign-in kept. Real path: the web app's own pages, host and sign-in service (pages/Board, services/boardAuth.ts), rendered with the app's providers over the boards' fake API and a stubbed fetch or Cognito; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures. Red on this break at its own assertion; green 3/3 after the restore. Pre-judged by another evaluator on the helper's own patch; this break is mine.
- **Judged again** by voc-eval2/1 on tree 4f6aa2cb at 7bbe541a2 (7.557.00's board writes moved its digest): the Break above, applied again, and its Red and Green are that run's, in a scratch tree equal to 7bbe541a2.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 7bbe541a2) as 7.515.00, taken for voc-eval (the Mac's 09:21: train 47's last records): a later carry edited this test's file or its chain, which moved its digest.
