---
item: 7.574.00
test: voc-datalake/lambda/stream/src/assistant/runtime/run.workspace-notice.test.ts::a plan refused after the move into default > has the stream say the sentence asking an administrator, once, and the card carry it
digest: b53bfc47c208cb9bf0392a65f7316de2601d14f593e94e4e231776700a239e31
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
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
@@ -286,1 +286,1 @@
-      : { workspaceSharesDeployment: true, workspaceSharedSentence: sentence };
+      : { workspaceSharesDeployment: true, workspaceSharedSentence: sentence.endsWith('ask your administrator.') ? SHARED_SENTENCE : sentence }; // voc-eval2 break
```

## Red

```
 ❯ src/assistant/runtime/run.workspace-notice.test.ts (6 tests | 1 failed | 5 skipped) 29ms
   ❯ a plan refused after the move into default (2)
     × has the stream say the sentence asking an administrator, once, and the card carry it 28ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/assistant/runtime/run.workspace-notice.test.ts > a plan refused after the move into default > has the stream say the sentence asking an administrator, once, and the card carry it
AssertionError: promise rejected "AssertionError: expected [] to strictly e… { …(4) }" instead of resolving
 ❯ src/assistant/runtime/run.workspace-notice.test.ts:114:59
Caused by: AssertionError: expected [] to strictly equal [ Array(1) ]
- Expected
+ Received
- [
-   "People and agents can't be changed in this workspace until the deployment's move into the default workspace is finished: ask your administrator.",
- ]
+ []
 ❯ saysOnce src/assistant/runtime/run.workspace-notice.test.ts:103:69
 ❯ src/assistant/runtime/run.workspace-notice.test.ts:114:5
```

The failure is the test's own expectation, shown above.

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
 ✓ src/assistant/runtime/run.workspace-notice.test.ts > a plan refused after the move into default > has the stream say the sentence asking an administrator, once, and the card carry it 23ms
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
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
