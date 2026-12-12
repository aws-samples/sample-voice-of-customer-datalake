---
item: 7.574.00
test: voc-datalake/lambda/stream/src/assistant/runtime/run.workspace-notice.test.ts::a plan refused after the move into default > has the stream say the sentence asking an administrator, once, and the card carry it
digest: cca7373e0dddeb5c2de36d98e04bbd6b990e39e3ea49b61ae49b8b6f7f4bd250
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/runtime/run.workspace-notice.test.ts -t '^a plan refused after the move into default > has the stream say the sentence asking an administrator, once, and the card carry it$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose files were made equal to voc-lead's train 55 tree (045d780aa: b9d92a780 with slice D's fix
staged), the gate's own pinned command. The author's tree was not edited.

## Break

The run swaps the ask-an-administrator sentence for the pre-move sentence, so the notice and the card say the old one. In the scratch tree:

```diff
--- a/voc-datalake/lambda/stream/src/assistant/runtime/run.ts
+++ b/voc-datalake/lambda/stream/src/assistant/runtime/run.ts
@@ -1,1 +1,1 @@
-      : { workspaceSharesDeployment: true, workspaceSharedSentence: sentence };
+      : { workspaceSharesDeployment: true, workspaceSharedSentence: sentence.endsWith('ask your administrator.') ? SHARED_SENTENCE : sentence }; // voc-eval2 break
```

## Red

```
   → promise rejected "AssertionError: expected [] to strictly e… { …(4) }" instead of resolving
 FAIL  src/assistant/runtime/run.workspace-notice.test.ts > a plan refused after the move into default > has the stream say the sentence asking an administrator, once, and the card carry it
AssertionError: promise rejected "AssertionError: expected [] to strictly e… { …(4) }" instead of resolving
Caused by: AssertionError: expected [] to strictly equal [ Array(1) ]
- Expected
+ Received
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ src/assistant/runtime/run.workspace-notice.test.ts > a plan refused after the move into default > has the stream say the sentence asking an administrator, once, and the card carry it 24ms
Test Files  1 passed (1)
Tests  1 passed | 5 skipped (6)
```

```
✓ src/assistant/runtime/run.workspace-notice.test.ts > a plan refused after the move into default > has the stream say the sentence asking an administrator, once, and the card carry it 24ms
Test Files  1 passed (1)
Tests  1 passed | 5 skipped (6)
```

```
✓ src/assistant/runtime/run.workspace-notice.test.ts > a plan refused after the move into default > has the stream say the sentence asking an administrator, once, and the card carry it 24ms
Test Files  1 passed (1)
Tests  1 passed | 5 skipped (6)
```

## Reasons

- **tests_item**: the test pins one of slice D's rules, the one the break above breaks (the run swaps the ask-an-administrator sentence for the pre-move sentence, so the notice and the card say the old one.).
- **real_path**: it drives the product's own code (run.ts) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: Inside saysOnce, expect(texts.filter(includes SHARED_MOVED_ASK_ADMINISTRATOR)).toStrictEqual([sentence]) gets [], so await expect(saysOnce(...)).resolves.toBeUndefined() fails.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
