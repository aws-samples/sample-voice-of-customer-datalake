---
item: 7.282.00
test: voc-datalake/lambda/stream/src/assistant/runtime/run.model-profile.test.ts::the profile model > leaves the chat on the deployment's model, and keeps every other surface on Haiku 5.5
digest: e25e2a5d0b06242faafff4f8e88539db35709208d0ebafec674e28741d771b42
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/author
sha: 3a35cad73b128a20ffa7b746ada12ae80d8581e5
tree: 6d50bd377617f86a683cd066d7f8637b37b34377
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

An e2e test user's chat and its capacity fallback run on the deployment's chat model and chain, as anyone's (the owner, 2026-12-04: a live check judges the model users get); every other surface of the e2e profile, the plan steps' agent worker, the API routes and the Python surfaces, stays on Haiku 5.5, and the profile's one structured line is logged only when a profile applies.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/runtime/run.model-profile.test.ts -t '^the profile model > leaves the chat on the deployment'"'"'s model, and keeps every other surface on Haiku 5\.5$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

## Break

An e2e user's chat runs on the profile's Haiku 5.5.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/runtime/run.ts b/voc-datalake/lambda/stream/src/assistant/runtime/run.ts
--- a/voc-datalake/lambda/stream/src/assistant/runtime/run.ts
+++ b/voc-datalake/lambda/stream/src/assistant/runtime/run.ts
@@ -312,7 +312,7 @@
   // The chat is not profiled (bedrock/model-profile.ts, the owner 2026-12-04): an e2e test user's chat runs on the
   // deployment's chat model, as anyone's.
   const modelId = chatModelForAttachments(
-    resolveChatModelId(await deps.resolveModel()),
+    String(claims['cognito:groups'] ?? '').includes('e2e') ? 'global.anthropic.claude-haiku-5-5' : resolveChatModelId(await deps.resolveModel()),
     partsOf(split.user.content).some((part) => part.type !== 'text'));
   // Packs never change below (only project write tools can be dropped), so the context event goes out first.
   // (an imported custom model is named by its key, never its ARN: bedrock/custom-models.ts shownModelId)
```

## Red

The recorded break replayed on this tree:

```
 × src/assistant/runtime/run.model-profile.test.ts > the profile model > leaves the chat on the deployment's model, and keeps every other surface on Haiku 5.5 12ms
 Test Files  1 failed (1)
      Tests  1 failed | 15 skipped (16)
 FAIL  src/assistant/runtime/run.model-profile.test.ts > the profile model > leaves the chat on the deployment's model, and keeps every other surface on Haiku 5.5
AssertionError: expected 'global.anthropic.claude-haiku-5-5' to be 'global.anthropic.claude-opus-5-5' // Object.is equality
```

## Green

Three runs after restoring (byte-equal), one at a time.

```
 ✓ src/assistant/runtime/run.model-profile.test.ts > the profile model > leaves the chat on the deployment's model, and keeps every other surface on Haiku 5.5 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/assistant/runtime/run.model-profile.test.ts > the profile model > leaves the chat on the deployment's model, and keeps every other surface on Haiku 5.5 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/assistant/runtime/run.model-profile.test.ts > the profile model > leaves the chat on the deployment's model, and keeps every other surface on Haiku 5.5 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

## Reasons

- **Tests the item.** Leaves the chat on the deployment's model, and keeps every other surface on Haiku 5.5.
- **Real path.** The real model profile (`bedrock/model-profile.ts`) and the chat runtime (`runtime/run.ts`, `runtime/loop.ts`) over the suite's fake model chain and claims; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (an e2e user's chat runs on the profile's Haiku 5.5), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Re-recorded** by voc-eval3/1: on the train at 3a35cad73: 7.328.00 (the e2e fallback's removal) changed run.model-profile.test.ts's neighbours (the stream's model-profile and fallback modules it imports), so its digest moved; its assertions are unchanged. Where the recorded break no longer applied as written, the same change was made again on today's code, and the diff above is that one. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
