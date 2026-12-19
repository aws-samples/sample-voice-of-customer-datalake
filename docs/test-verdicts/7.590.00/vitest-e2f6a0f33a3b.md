---
item: 7.590.00
test: voc-datalake/frontend/src/api/client.test.ts::the engineering agents' calls name their own workspace > names the engineering agents' workspace once the API says it, on the 401 retry too
digest: ae9923929a8fd76ad3c14d983bda456348c4fe29c2723044fa4156fc17bf5d51
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: 243444ff4
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-c Option A's rest, slice 3: the engineering agents in default after the move (docs/multi-workspace.md, 3g3-c; the route split's "until 3g3-c"). Nothing changes while the engineering scope is the literal `default` but three things that were wrong already: an engineering call from the web app or MCP inside a workspace no longer sends that workspace's header (with the projects seam on it answered 409 `not_per_workspace_yet`), M2's `agents` step copies the engineering agents and flows instead of refusing them, and a token minted in a workspace is no longer offered the engineering tools. Once M3's step 7 deploy makes the scope default's id (`-c engineeringWorkspace`), the engineering agents act in default, for default's admins.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/api/client.test.ts -t '^the engineering agents'"'"' calls name their own workspace > names the engineering agents'"'"' workspace once the API says it, on the 401 retry too$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to ad1817090 with its staged landing fix (the `tree` above), recorded at ad1817090.

## Break

FetchApi's 401 retry rebuilds the headers from the caller's asked scope, not the engineering scope.

```diff
diff --git a/voc-datalake/frontend/src/api/client.ts b/voc-datalake/frontend/src/api/client.ts
--- a/voc-datalake/frontend/src/api/client.ts
+++ b/voc-datalake/frontend/src/api/client.ts
@@ -194,7 +194,7 @@
   
   if (response.status === 401) {
     try {
-      return await handleUnauthorized<T>(fullUrl, options, scope)
+      return await handleUnauthorized<T>(fullUrl, options, asked) // voc-eval break
     } catch {
       // Carries the reason to /login so the user is told the session ended,
       // instead of meeting a bare login form after a working-looking app.
```

## Red

```
     × names the engineering agents' workspace once the API says it, on the 401 retry too 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 186 skipped (187)
 FAIL  src/api/client.test.ts > the engineering agents' calls name their own workspace > names the engineering agents' workspace once the API says it, on the 401 retry too
AssertionError: expected [ …(3) ] to strictly equal [ …(3) ]
- Expected
+ Received
-   "ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9",
+   undefined,
 ❯ src/api/client.test.ts:376:8
```

## Green

After `client.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/api/client.test.ts > the engineering agents' calls name their own workspace > names the engineering agents' workspace once the API says it, on the 401 retry too 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 186 skipped (187)
```

```
 ✓ src/api/client.test.ts > the engineering agents' calls name their own workspace > names the engineering agents' workspace once the API says it, on the 401 retry too 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 186 skipped (187)
```

```
 ✓ src/api/client.test.ts > the engineering agents' calls name their own workspace > names the engineering agents' workspace once the API says it, on the 401 retry too 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 186 skipped (187)
```

## Reasons

- **Tests the item.** Names the engineering agents' workspace once the API says it, on the 401 retry too.
- **Real path.** After a token refresh an engineering call goes without default's header (or with the current workspace's), so it meets the 409 and the user's action (steer, run request) fails once the session renews.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (fetchApi's 401 retry rebuilds the headers from the caller's asked scope, not the engineering scope), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
