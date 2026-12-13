---
item: 7.590.00
test: voc-datalake/lambda/stream/src/assistant/tools/internal-api.test.ts::buildProxyEvent > keeps the engineering settings and setup on the caller's workspace, as the web app does
digest: f6587abfe18c182125a1f1d22ba1bd0e05e7758b977ee1209c375522393b83b4
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/internal-api.test.ts -t '^buildProxyEvent > keeps the engineering settings and setup on the caller'"'"'s workspace, as the web app does$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/lambda/stream` of a scratch tree whose `voc-datalake` was made equal to ad1817090 with its staged landing fix (the `tree` above), recorded at ad1817090.

## Break

The assistant sends the engineering settings and setup calls to the engineering scope's workspace instead of the caller's.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/internal-api.ts b/voc-datalake/lambda/stream/src/assistant/tools/internal-api.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/internal-api.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/internal-api.ts
@@ -236,7 +236,7 @@
 function namedWorkspace(call: ApiCall, claims: CallerClaims, moved: boolean): string | undefined {
   // The engineering pages per workspace (lambda/shared/engineering_workspace.py `MOVED`: settings and setup) act in
   // the workspace a request names: the caller's own, as the web app's requestScope keeps them.
-  if (call.fn === 'agents' && PER_WORKSPACE_PATH.test(call.path)) return claims['voc:workspace'];
+  // voc-eval break
   if (call.fn === 'agents' && ENGINEERING_PATH.test(call.path)) return runsWorkspace();
   if (deploymentScoped(call, moved)) return undefined;
   return claims['voc:workspace'];
```

## Red

```
     × keeps the engineering settings and setup on the caller's workspace, as the web app does 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 101 skipped (102)
 FAIL  src/assistant/tools/internal-api.test.ts > buildProxyEvent > keeps the engineering settings and setup on the caller's workspace, as the web app does
AssertionError: expected [ { …(2) }, { …(2) } ] to strictly equal [ { …(2) }, { …(2) } ]
- Expected
+ Received
-     "X-Workspace-Id": "ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8",
+     "X-Workspace-Id": "ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9",
-     "X-Workspace-Id": "ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8",
+     "X-Workspace-Id": "ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9",
 ❯ src/assistant/tools/internal-api.test.ts:155:47
```

The failure is the test's own expectation, shown above.

## Green

After `internal-api.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/tools/internal-api.test.ts > buildProxyEvent > keeps the engineering settings and setup on the caller's workspace, as the web app does 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 101 skipped (102)
```

```
 ✓ src/assistant/tools/internal-api.test.ts > buildProxyEvent > keeps the engineering settings and setup on the caller's workspace, as the web app does 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 101 skipped (102)
```

```
 ✓ src/assistant/tools/internal-api.test.ts > buildProxyEvent > keeps the engineering settings and setup on the caller's workspace, as the web app does 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 101 skipped (102)
```

## Reasons

- **Tests the item.** Keeps the engineering settings and setup on the caller's workspace, as the web app does.
- **Real path.** The assistant reads or changes default's engineering settings when a user asks about their own workspace's.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the assistant sends the engineering settings and setup calls to the engineering scope's workspace instead of the caller's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
