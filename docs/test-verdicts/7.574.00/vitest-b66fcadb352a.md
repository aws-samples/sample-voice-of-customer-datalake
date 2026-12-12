---
item: 7.574.00
test: voc-datalake/lambda/stream/src/assistant/runtime/deployment-freeze.test.ts::the metric of a failed read (the ops alarm on an unreadable freeze) > counts a failed read under the plan step's own service when it is given (voc-plan-step)
digest: 55936ed13a88c5a1ff82fd571baf80c469e437a3f722c1cda8664d2a6acbe6bc
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: 0cee5f603
tree: 2dbe9b42f5ba5ab2a27cd0eecf40c5d7b059cf1b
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/runtime/deployment-freeze.test.ts -t '^the metric of a failed read \(the ops alarm on an unreadable freeze\) > counts a failed read under the plan step'"'"'s own service when it is given \(voc-plan-step\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose files were made equal to voc-lead's train 55 tree (045d780aa: b9d92a780 with slice D's fix
staged), the gate's own pinned command. The author's tree was not edited.

## Break

The metric line ignores the given service and is always counted under voc-chat-stream. In the scratch tree:

```diff
--- a/voc-datalake/lambda/stream/src/assistant/runtime/deployment-freeze.ts
+++ b/voc-datalake/lambda/stream/src/assistant/runtime/deployment-freeze.ts
@@ -1,1 +1,1 @@
-    emit(freezeUnreadableMetricLine(asked, service));
+    emit(freezeUnreadableMetricLine(asked)); // voc-eval2 break
```

## Red

```
   → expected "vi.fn()" to be called once with arguments: [ Array(1) ]
Received:
 FAIL  src/assistant/runtime/deployment-freeze.test.ts > the metric of a failed read (the ops alarm on an unreadable freeze) > counts a failed read under the plan step's own service when it is given (voc-plan-step)
AssertionError: expected "vi.fn()" to be called once with arguments: [ Array(1) ]
Received:
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ src/assistant/runtime/deployment-freeze.test.ts > the metric of a failed read (the ops alarm on an unreadable freeze) > counts a failed read under the plan step's own service when it is given (voc-plan-step) 2ms
Test Files  1 passed (1)
Tests  1 passed | 48 skipped (49)
```

```
✓ src/assistant/runtime/deployment-freeze.test.ts > the metric of a failed read (the ops alarm on an unreadable freeze) > counts a failed read under the plan step's own service when it is given (voc-plan-step) 2ms
Test Files  1 passed (1)
Tests  1 passed | 48 skipped (49)
```

```
✓ src/assistant/runtime/deployment-freeze.test.ts > the metric of a failed read (the ops alarm on an unreadable freeze) > counts a failed read under the plan step's own service when it is given (voc-plan-step) 3ms
Test Files  1 passed (1)
Tests  1 passed | 48 skipped (49)
```

## Reasons

- **tests_item**: the test pins one of slice D's rules, the one the break above breaks (the metric line ignores the given service and is always counted under voc-chat-stream.).
- **real_path**: it drives the product's own code (deployment-freeze.ts) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: expect(emit).toHaveBeenCalledExactlyOnceWith(freezeUnreadableMetricLine(5, 'voc-plan-step')) fails because the line emitted has service voc-chat-stream.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 2dbe9b42 at 0cee5f603: its file moved in 7.576.00, and the gate's own fix (7.579.00) now reads its passing line outside the describe's words ("a failed read" had read as a failure). The Break above, applied again, and its Red and Green are that run's; the Item, Command and Reasons still hold.
