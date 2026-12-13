---
item: 7.574.00
test: voc-datalake/lambda/stream/src/assistant/tools/internal-api.test.ts::the workspace header once the deployment has moved into default > keeps a user's category access without the header, and every other call with it
digest: f6587abfe18c182125a1f1d22ba1bd0e05e7758b977ee1209c375522393b83b4
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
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

The route split's slice D (7.574.00, voc-mp-e; docs/multi-workspace.md (e4)): once the deployment has moved into its default workspace (the cut-over's mark), the chat stream answers a run naming no workspace the 409 `workspace_required` and its moved sentences point to default, the stream's and the plan step's agents calls name the workspace, and a deployment token's global MCP call is refused, saying how to make one in default; under M3's hold each answers the retryable freeze, and an unreadable mark never lets a call through.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/internal-api.test.ts -t '^the workspace header once the deployment has moved into default > keeps a user'"'"'s category access without the header, and every other call with it$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose files were made equal to voc-lead's train 55 tree (045d780aa: b9d92a780 with slice D's fix
staged), the gate's own pinned command. The author's tree was not edited.

## Break

Once moved, a user's category access gets the workspace header instead of staying with the deployment. In the scratch tree:

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/internal-api.ts b/voc-datalake/lambda/stream/src/assistant/tools/internal-api.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/internal-api.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/internal-api.ts
@@ -220,7 +220,7 @@
  * ({@link ENGINEERING_PATH}); a user's category access stays the deployment's row (docs (e4), owed on its own).
  */
 export function deploymentScoped(call: ApiCall, moved: boolean = false): boolean {
-  if (call.fn === 'users') return USER_ACCESS_PATH.test(call.path);
+  if (call.fn === 'users') return !moved && USER_ACCESS_PATH.test(call.path); // voc-eval2 break
   if (call.fn !== 'agents') return false;
   if (ENGINEERING_PATH.test(call.path)) return true;
   return !moved && !call.path.startsWith('/agents/plans');
```

## Red

```
     × keeps a user's category access without the header, and every other call with it 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 101 skipped (102)
 FAIL  src/assistant/tools/internal-api.test.ts > the workspace header once the deployment has moved into default > keeps a user's category access without the header, and every other call with it
AssertionError: expected { …(2) } to strictly equal { 'Content-Type': 'application/json' }
- Expected
+ Received
+   "X-Workspace-Id": "ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8",
 ❯ src/assistant/tools/internal-api.test.ts:484:58
```

## Green

After the file was copied back and compared byte-identical:

```
✓ src/assistant/tools/internal-api.test.ts > the workspace header once the deployment has moved into default > keeps a user's category access without the header, and every other call with it 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 101 skipped (102)
```

```
✓ src/assistant/tools/internal-api.test.ts > the workspace header once the deployment has moved into default > keeps a user's category access without the header, and every other call with it 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 101 skipped (102)
```

```
✓ src/assistant/tools/internal-api.test.ts > the workspace header once the deployment has moved into default > keeps a user's category access without the header, and every other call with it 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 101 skipped (102)
```

## Reasons

- **tests_item**: the test pins one of slice D's rules, the one the break above breaks (once moved, a user's category access gets the workspace header instead of staying with the deployment.).
- **real_path**: it drives the product's own code (internal-api.ts) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: expect(buildProxyEvent(access, IN_WS, true).headers).toStrictEqual(WITHOUT) fails because X-Workspace-Id is present.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval/248 on voc-lead's train 58 (at ad1817090 with its staged landing fix, tree 87e705c5): train 58 (7.582.00 to 7.591.00) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
