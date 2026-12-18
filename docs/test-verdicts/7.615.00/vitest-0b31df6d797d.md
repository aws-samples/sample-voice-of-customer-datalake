---
item: 7.615.00
test: voc-datalake/lambda/stream/src/assistant/runtime/run.workspace-deleted.test.ts::a chat run whose workspace is deleted while it runs > ends with the one 404 before its next tool round reads anything
digest: 15ed98462780d4d1f45c180c06ee4feb59b1d6ea43d3db471ff6dc3436b4ed76
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 2038bc33e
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

The Kiro CLI harness, end to end: a deployment's Kiro key stored from the app (an SSM SecureString the API writes and never reads back), read only by a Kiro session under a policy of its own launch;…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/runtime/run.workspace-deleted.test.ts -t '^a chat run whose workspace is deleted while it runs > ends with the one 404 before its next tool round reads anything$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The chat run's tool round goes without the status read.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/runtime/loop.ts b/voc-datalake/lambda/stream/src/assistant/runtime/loop.ts
--- a/voc-datalake/lambda/stream/src/assistant/runtime/loop.ts
+++ b/voc-datalake/lambda/stream/src/assistant/runtime/loop.ts
@@ -270,7 +270,6 @@
   const encrypted = encodeReasoning(state.content);
   if (encrypted) input.emitter.emit(events.reasoningEncrypted(messageId, encrypted));
 
-  await assertWorkspaceLive(input.ctx);
   const toolRound = await runToolCalls(state.toolUses, input.toolset, input.ctx, input.emitter, messageId);
   result.sources.push(...toolRound.sources);
   result.webSources.push(...toolRound.webSources);
```

## Red

```
     × ends with the one 404 before its next tool round reads anything 19ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
 FAIL  src/assistant/runtime/run.workspace-deleted.test.ts > a chat run whose workspace is deleted while it runs > ends with the one 404 before its next tool round reads anything
AssertionError: expected { reads: 2, statusReads: 1, …(2) } to strictly equal { reads: 1, statusReads: 3, …(2) }
- Expected
+ Received
-   "error": "Workspace not found",
-   "finished": false,
-   "reads": 1,
-   "statusReads": 3,
+   "error": undefined,
+   "finished": true,
+   "reads": 2,
+   "statusReads": 1,
 ❯ src/assistant/runtime/run.workspace-deleted.test.ts:67:38
```

## Green

After `loop.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/assistant/runtime/run.workspace-deleted.test.ts > a chat run whose workspace is deleted while it runs > ends with the one 404 before its next tool round reads anything 14ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/assistant/runtime/run.workspace-deleted.test.ts > a chat run whose workspace is deleted while it runs > ends with the one 404 before its next tool round reads anything 14ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/assistant/runtime/run.workspace-deleted.test.ts > a chat run whose workspace is deleted while it runs > ends with the one 404 before its next tool round reads anything 13ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **Tests the item.** Ends with the one 404 before its next tool round reads anything.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the chat run's tool round goes without the status read), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.615.00's (voc-mp-d's a88d338a1, pre-judged GO) at 2038bc33e with 7.615.00 in the tree. The break is one this test's commit was pre-judged on.
