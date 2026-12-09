---
item: 7.515.00
test: voc-datalake/frontend/src/pages/Board/Board.test.tsx::a workspace's public boards (/board/<workspace>/<board>) > sends an app user on the sign-in page of a workspace's board to the workspace's page in the app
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Board/Board.test.tsx -t '^a workspace'"'"'s public boards \(\/board\/<workspace>\/<board>\) > sends an app user on the sign-in page of a workspace'"'"'s board to the workspace'"'"'s page in the app$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run
changes), from the root of my scratch tree at 16f6402a9 (the same code as voc-mp-work's HEAD).

## Break

In `voc-datalake/frontend/src/pages/Board/boardHost.ts`, `pathOf(placeSegments(place).slice(1))}`)` became `pathOf(placeSegments(place).slice(2))}`)  // voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/frontend/src/pages/Board/boardHost.ts b/voc-datalake/frontend/src/pages/Board/boardHost.ts
index daa5da0de..000e6c8af 100644
--- a/voc-datalake/frontend/src/pages/Board/boardHost.ts
+++ b/voc-datalake/frontend/src/pages/Board/boardHost.ts
@@ -182,7 +182,7 @@ export function workspaceAppPath(place: BoardPlace): string | null {
   const workspace = placeWorkspace(place)
   if (workspace === undefined) return null
   // The same segments after the workspace's: `<board>[/<requestId>]` or `requests/<requestId>`, under the app's boards.
-  return workspaceUrl(workspace, `${APP_BOARDS_PATH}${pathOf(placeSegments(place).slice(1))}`)
+  return workspaceUrl(workspace, `${APP_BOARDS_PATH}${pathOf(placeSegments(place).slice(2))}`)  // voc-eval3 break
 }
 
 /** The cache partition of a board session: the deployment's boards, or one workspace's public ones. */
```

## Red

```
 × src/pages/Board/Board.test.tsx > a workspace's public boards (/board/<workspace>/<board>) > sends an app user on the sign-in page of a workspace's board to the workspace's page in the app 5036ms
 Test Files  1 failed (1)
      Tests  1 failed | 37 skipped (38)
 FAIL  src/pages/Board/Board.test.tsx > a workspace's public boards (/board/<workspace>/<board>) > sends an app user on the sign-in page of a workspace's board to the workspace's page in the app
AssertionError: expected "vi.fn()" to be called with arguments: [ Array(1) ]
```

## Green

Three runs after restoring the file (byte-equal), one at a time.

```
 ✓ src/pages/Board/Board.test.tsx > a workspace's public boards (/board/<workspace>/<board>) > sends an app user on the sign-in page of a workspace's board to the workspace's page in the app 27ms
 Test Files  1 passed (1)
      Tests  1 passed | 37 skipped (38)
```

```
 ✓ src/pages/Board/Board.test.tsx > a workspace's public boards (/board/<workspace>/<board>) > sends an app user on the sign-in page of a workspace's board to the workspace's page in the app 26ms
 Test Files  1 passed (1)
      Tests  1 passed | 37 skipped (38)
```

```
 ✓ src/pages/Board/Board.test.tsx > a workspace's public boards (/board/<workspace>/<board>) > sends an app user on the sign-in page of a workspace's board to the workspace's page in the app 26ms
 Test Files  1 passed (1)
      Tests  1 passed | 37 skipped (38)
```

## Reasons

An app user on a workspace board's sign-in page is sent to that board's page in the app, in that workspace. Real path: the web app's own pages, host and sign-in service (pages/Board, services/boardAuth.ts), rendered with the app's providers over the boards' fake API and a stubbed fetch or Cognito; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures. Red on this break at its own assertion; green 3/3 after the restore. Pre-judged by another evaluator on the helper's own patch; this break is mine.
