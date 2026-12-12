---
item: 7.574.00
test: voc-datalake/lambda/stream/src/assistant/session/workspace-sharing.move.test.ts::createWorkspaceSharing, told the move > answers none for the moved default, and the moved sentences elsewhere
digest: c18c817e69bef8296d00291cb0ebcc9cbf0e620532dd6fb178b3531111dd9e6e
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/session/workspace-sharing.move.test.ts -t '^createWorkspaceSharing, told the move > answers none for the moved default, and the moved sentences elsewhere$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose files were made equal to voc-lead's train 55 tree (045d780aa: b9d92a780 with slice D's fix
staged), the gate's own pinned command. The author's tree was not edited.

## Break

refusalIn picks the sentence without the move, so the moved sentences are never given. In the scratch tree:

```diff
--- a/voc-datalake/lambda/stream/src/assistant/session/workspace-sharing.ts
+++ b/voc-datalake/lambda/stream/src/assistant/session/workspace-sharing.ts
@@ -1,1 +1,1 @@
-      return sharedRefused(meta.slug, workspace, state, resolved) ? refusalSentence(meta.slug, state) : undefined;
+      return sharedRefused(meta.slug, workspace, state, resolved) ? refusalSentence(meta.slug, undefined) : undefined; // voc-eval2 break
```

## Red

```
   → expected [ undefined, …(2) ] to strictly equal [ undefined, …(2) ]
 FAIL  src/assistant/session/workspace-sharing.move.test.ts > createWorkspaceSharing, told the move > answers none for the moved default, and the moved sentences elsewhere
AssertionError: expected [ undefined, …(2) ] to strictly equal [ undefined, …(2) ]
- Expected
+ Received
     98|       .toStrictEqual([undefined, SHARED_MOVED_ASK_ADMINISTRATOR, SHARE…
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ src/assistant/session/workspace-sharing.move.test.ts > createWorkspaceSharing, told the move > answers none for the moved default, and the moved sentences elsewhere 3ms
Test Files  1 passed (1)
Tests  1 passed | 25 skipped (26)
```

```
✓ src/assistant/session/workspace-sharing.move.test.ts > createWorkspaceSharing, told the move > answers none for the moved default, and the moved sentences elsewhere 3ms
Test Files  1 passed (1)
Tests  1 passed | 25 skipped (26)
```

```
✓ src/assistant/session/workspace-sharing.move.test.ts > createWorkspaceSharing, told the move > answers none for the moved default, and the moved sentences elsewhere 3ms
Test Files  1 passed (1)
Tests  1 passed | 25 skipped (26)
```

## Reasons

- **tests_item**: the test pins one of slice D's rules, the one the break above breaks (refusalIn picks the sentence without the move, so the moved sentences are never given.).
- **real_path**: it drives the product's own code (workspace-sharing.ts) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: expect([DEFAULT, SQUATTER, OTHER]).toStrictEqual([undefined, SHARED_MOVED_ASK_ADMINISTRATOR, SHARED_UNTIL_SWITCHED_MOVED]) fails because SQUATTER and OTHER get SHARED_UNTIL_SWITCHED.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
