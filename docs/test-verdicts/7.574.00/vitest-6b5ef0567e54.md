---
item: 7.574.00
test: voc-datalake/lambda/stream/src/assistant/runtime/deployment-freeze.test.ts::the move told to a reader that only says less (lambda/shared/deployment_freeze.py move_state) > logs and counts nothing for a read that fails, and answers it unknown
digest: 55936ed13a88c5a1ff82fd571baf80c469e437a3f722c1cda8664d2a6acbe6bc
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: 1538fac19
tree: 018f9f964e279801064c592107dfb7b913108014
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/runtime/deployment-freeze.test.ts -t '^the move told to a reader that only says less \(lambda\/shared\/deployment_freeze\.py move_state\) > logs and counts nothing for a read that fails, and answers it unknown$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose files were made equal to voc-lead's train 55 tree (045d780aa: b9d92a780 with slice D's fix
staged), the gate's own pinned command. The author's tree was not edited.

## Break

A failed read asked through moveState (quiet) is now logged and counted, though it should be silent. In the scratch tree: (Refitted at train 55, 7.576.00, to the code as 7.575.00's fix left it: the same break of the same rule; the quiet return for a failed read moved out of the old catch into the one-line 'unread' branch after readState(); the quiet early return when there is no table is left alone.)

```diff
--- a/voc-datalake/lambda/stream/src/assistant/runtime/deployment-freeze.ts
+++ b/voc-datalake/lambda/stream/src/assistant/runtime/deployment-freeze.ts
@@ -1,1 +1,1 @@
-    if ('unread' in read) return quiet ? undefined : failed(failureLine(read.unread), asked);
+    if ('unread' in read) return failed(failureLine(read.unread), asked); // voc-eval2 break
```

## Red

```
   → expected [ 1, 1 ] to strictly equal [ +0, +0 ]
 FAIL  src/assistant/runtime/deployment-freeze.test.ts > the move told to a reader that only says less (lambda/shared/deployment_freeze.py move_state) > logs and counts nothing for a read that fails, and answers it unknown
AssertionError: expected [ 1, 1 ] to strictly equal [ +0, +0 ]
- Expected
+ Received
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ src/assistant/runtime/deployment-freeze.test.ts > the move told to a reader that only says less (lambda/shared/deployment_freeze.py move_state) > logs and counts nothing for a read that fails, and answers it unknown 2ms
Test Files  1 passed (1)
Tests  1 passed | 48 skipped (49)
```

```
✓ src/assistant/runtime/deployment-freeze.test.ts > the move told to a reader that only says less (lambda/shared/deployment_freeze.py move_state) > logs and counts nothing for a read that fails, and answers it unknown 2ms
Test Files  1 passed (1)
Tests  1 passed | 48 skipped (49)
```

```
✓ src/assistant/runtime/deployment-freeze.test.ts > the move told to a reader that only says less (lambda/shared/deployment_freeze.py move_state) > logs and counts nothing for a read that fails, and answers it unknown 2ms
Test Files  1 passed (1)
Tests  1 passed | 48 skipped (49)
```

## Reasons

- **tests_item**: the test pins one of slice D's rules, the one the break above breaks (a failed read asked through moveState (quiet) is now logged and counted, though it should be silent.).
- **real_path**: it drives the product's own code (deployment-freeze.ts) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: expect([warn.mock.calls.length, emit.mock.calls.length]).toStrictEqual([0, 0]) fails with [1, 1] (moveState still answers undefined).
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 018f9f96 at 1538fac19 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
