---
item: 7.515.00
test: voc-datalake/frontend/src/services/boardAuth.test.ts::a new person > names a workspace's public board in ClientMetadata (board_workspace) beside the review link's share_id
digest: 42a7a8fd94d17c894a4033e2a852e5ab650f71dfd662b8ae3206a426c200beb4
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/services/boardAuth.test.ts -t '^a new person > names a workspace'"'"'s public board in ClientMetadata \(board_workspace\) beside the review link'"'"'s share_id$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run
changes), from the root of my scratch tree at 16f6402a9 (the same code as voc-mp-work's HEAD).

## Break

In `voc-datalake/frontend/src/services/boardAuth.ts`, `...(isTargetWorkspace(target.workspace) ? { board_workspace: target.workspace } : {}),` became `...({}),  // voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/frontend/src/services/boardAuth.ts b/voc-datalake/frontend/src/services/boardAuth.ts
index 6b118dc44..83342e697 100644
--- a/voc-datalake/frontend/src/services/boardAuth.ts
+++ b/voc-datalake/frontend/src/services/boardAuth.ts
@@ -111,7 +111,7 @@ function targetFields(target: SignInTarget): Pick<PendingSignIn, 'board' | 'work
 function signUpMetadata(target: SignInTarget): Record<string, string> {
   return {
     ...(isReviewPath(target.returnTo) ? { share_id: target.returnTo.split('/').at(-1) ?? '' } : {}),
-    ...(isTargetWorkspace(target.workspace) ? { board_workspace: target.workspace } : {}),
+    ...({}),  // voc-eval3 break
   }
 }
```

## Red

```
 × src/services/boardAuth.test.ts > a new person > names a workspace's public board in ClientMetadata (board_workspace) beside the review link's share_id 10ms
 Test Files  1 failed (1)
      Tests  1 failed | 41 skipped (42)
 FAIL  src/services/boardAuth.test.ts > a new person > names a workspace's public board in ClientMetadata (board_workspace) beside the review link's share_id
AssertionError: expected {} to strictly equal { board_workspace: 'northwind-labs' }
```

## Green

Three runs after restoring the file (byte-equal), one at a time.

```
 ✓ src/services/boardAuth.test.ts > a new person > names a workspace's public board in ClientMetadata (board_workspace) beside the review link's share_id 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 41 skipped (42)
```

```
 ✓ src/services/boardAuth.test.ts > a new person > names a workspace's public board in ClientMetadata (board_workspace) beside the review link's share_id 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 41 skipped (42)
```

```
 ✓ src/services/boardAuth.test.ts > a new person > names a workspace's public board in ClientMetadata (board_workspace) beside the review link's share_id 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 41 skipped (42)
```

## Reasons

A new person's sign-up from a workspace's public board names the workspace in `ClientMetadata` (`board_workspace`), beside a review link's `share_id`. Real path: the web app's own pages, host and sign-in service (pages/Board, services/boardAuth.ts), rendered with the app's providers over the boards' fake API and a stubbed fetch or Cognito; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures. Red on this break at its own assertion; green 3/3 after the restore. Pre-judged by another evaluator on the helper's own patch; this break is mine.
