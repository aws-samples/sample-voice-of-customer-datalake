---
item: 7.282.00
test: voc-datalake/lambda/stream/src/assistant/runtime/run.model-profile.test.ts::the profile model > leaves the chat on the deployment's model, and keeps every other surface on Haiku 5.5
digest: 84b7da54ba2b8d1545231ca03c33351c7d4f6e6cd543996f34aa3d017e3de640
verdict: ACCEPT
evaluator: voc-eval/211
author: voc-mp-e/author
sha: d3f02b10e
tree: 738d33edf31b8cb9e9bdf1ca5fad36dcaacad0e5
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

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 1f718b081, the carry's base.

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

```
     × leaves the chat on the deployment's model, and keeps every other surface on Haiku 5.5 14ms
 Test Files  1 failed (1)
      Tests  1 failed | 17 skipped (18)
 FAIL  src/assistant/runtime/run.model-profile.test.ts > the profile model > leaves the chat on the deployment's model, and keeps every other surface on Haiku 5.5
AssertionError: expected 'global.anthropic.claude-haiku-5-5' to be 'global.anthropic.claude-opus-5-5' // Object.is equality
Expected: "global.anthropic.claude-opus-5-5"
Received: "global.anthropic.claude-haiku-5-5"
 ❯ src/assistant/runtime/run.model-profile.test.ts:56:34
```

The failure is the test's own expectation, shown above.

## Green

After `run.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/runtime/run.model-profile.test.ts > the profile model > leaves the chat on the deployment's model, and keeps every other surface on Haiku 5.5 12ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

```
 ✓ src/assistant/runtime/run.model-profile.test.ts > the profile model > leaves the chat on the deployment's model, and keeps every other surface on Haiku 5.5 10ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

```
 ✓ src/assistant/runtime/run.model-profile.test.ts > the profile model > leaves the chat on the deployment's model, and keeps every other surface on Haiku 5.5 10ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

## Reasons

- **Tests the item.** Leaves the chat on the deployment's model, and keeps every other surface on Haiku 5.5.
- **Real path.** The real model profile (`bedrock/model-profile.ts`) and the chat runtime (`runtime/run.ts`, `runtime/loop.ts`) over the suite's fake model chain and claims; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (an e2e user's chat runs on the profile's Haiku 5.5), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
