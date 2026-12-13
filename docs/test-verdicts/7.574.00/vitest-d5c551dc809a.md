---
item: 7.574.00
test: voc-datalake/lambda/stream/src/assistant/tools/internal-api.test.ts::the workspace header once the deployment has moved into default > goes as before the move when it is not known (an unknown move, the default)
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/internal-api.test.ts -t '^the workspace header once the deployment has moved into default > goes as before the move when it is not known \(an unknown move, the default\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose files were made equal to voc-lead's train 55 tree (045d780aa: b9d92a780 with slice D's fix
staged), the gate's own pinned command. The author's tree was not edited.

## Break

deploymentScoped now assumes moved when it is not told, so an agents call is no longer deployment-scoped by default. In the scratch tree:

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/internal-api.ts b/voc-datalake/lambda/stream/src/assistant/tools/internal-api.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/internal-api.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/internal-api.ts
@@ -219,7 +219,7 @@
  * workspace header (outside a workspace they would answer the move's 409), but the engineering family's
  * ({@link ENGINEERING_PATH}); a user's category access stays the deployment's row (docs (e4), owed on its own).
  */
-export function deploymentScoped(call: ApiCall, moved: boolean = false): boolean {
+export function deploymentScoped(call: ApiCall, moved: boolean = true): boolean { // voc-eval2 break
   if (call.fn === 'users') return USER_ACCESS_PATH.test(call.path);
   if (call.fn !== 'agents') return false;
   if (ENGINEERING_PATH.test(call.path)) return true;
```

## Red

```
     × goes as before the move when it is not known (an unknown move, the default) 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 101 skipped (102)
 FAIL  src/assistant/tools/internal-api.test.ts > the workspace header once the deployment has moved into default > goes as before the move when it is not known (an unknown move, the default)
AssertionError: expected [ …(2) ] to strictly equal [ …(2) ]
- Expected
+ Received
-   true,
+   false,
 ❯ src/assistant/tools/internal-api.test.ts:490:76
```

## Green

After the file was copied back and compared byte-identical:

```
✓ src/assistant/tools/internal-api.test.ts > the workspace header once the deployment has moved into default > goes as before the move when it is not known (an unknown move, the default) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 101 skipped (102)
```

```
✓ src/assistant/tools/internal-api.test.ts > the workspace header once the deployment has moved into default > goes as before the move when it is not known (an unknown move, the default) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 101 skipped (102)
```

```
✓ src/assistant/tools/internal-api.test.ts > the workspace header once the deployment has moved into default > goes as before the move when it is not known (an unknown move, the default) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 101 skipped (102)
```

## Reasons

- **tests_item**: the test pins one of slice D's rules, the one the break above breaks (deploymentScoped now assumes moved when it is not told, so an agents call is no longer deployment-scoped by default.).
- **real_path**: it drives the product's own code (internal-api.ts) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: expect([buildProxyEvent(call, IN_WS).headers, deploymentScoped(call)]).toStrictEqual([WITHOUT, true]) fails because deploymentScoped(call) is false.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval/248 on voc-lead's train 58 (at ad1817090 with its staged landing fix, tree 87e705c5): train 58 (7.582.00 to 7.591.00) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
