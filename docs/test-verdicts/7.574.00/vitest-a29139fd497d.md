---
item: 7.574.00
test: voc-datalake/lambda/stream/src/assistant/tools/internal-api.test.ts::the workspace header once the deployment has moved into default > keeps a user's category access without the header, and every other call with it
digest: 4e51b08c6f74c13888501bc52b358a862f576389cb6a0b296f0413c779b16f7d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: b9d92a780
tree: 045d780aac5427655dd56c08b290cf6c5fd4979c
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
--- a/voc-datalake/lambda/stream/src/assistant/tools/internal-api.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/internal-api.ts
@@ -1,1 +1,1 @@
-  if (call.fn === 'users') return USER_ACCESS_PATH.test(call.path);
+  if (call.fn === 'users') return !moved && USER_ACCESS_PATH.test(call.path); // voc-eval2 break
```

## Red

```
   → expected { …(2) } to strictly equal { 'Content-Type': 'application/json' }
 FAIL  src/assistant/tools/internal-api.test.ts > the workspace header once the deployment has moved into default > keeps a user's category access without the header, and every other call with it
AssertionError: expected { …(2) } to strictly equal { 'Content-Type': 'application/json' }
- Expected
+ Received
    439|     expect(buildProxyEvent(access, IN_WS, true).headers).toStrictEqual…
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ src/assistant/tools/internal-api.test.ts > the workspace header once the deployment has moved into default > keeps a user's category access without the header, and every other call with it 1ms
Test Files  1 passed (1)
Tests  1 passed | 91 skipped (92)
```

```
✓ src/assistant/tools/internal-api.test.ts > the workspace header once the deployment has moved into default > keeps a user's category access without the header, and every other call with it 1ms
Test Files  1 passed (1)
Tests  1 passed | 91 skipped (92)
```

```
✓ src/assistant/tools/internal-api.test.ts > the workspace header once the deployment has moved into default > keeps a user's category access without the header, and every other call with it 1ms
Test Files  1 passed (1)
Tests  1 passed | 91 skipped (92)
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
