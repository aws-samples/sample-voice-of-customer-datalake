---
item: 7.282.00
test: voc-datalake/lambda/stream/src/assistant/runtime/run.model-profile.test.ts::a run > of an e2e test user falls back along the deployment's chain, as anyone's does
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/runtime/run.model-profile.test.ts -t '^a run > of an e2e test user falls back along the deployment'"'"'s chain, as anyone'"'"'s does$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

## Break

The chat's fallback chain is the profile's for an e2e user.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/runtime/loop.ts b/voc-datalake/lambda/stream/src/assistant/runtime/loop.ts
index 45a81df0d..813c3739c 100644
--- a/voc-datalake/lambda/stream/src/assistant/runtime/loop.ts
+++ b/voc-datalake/lambda/stream/src/assistant/runtime/loop.ts
@@ -202,7 +202,7 @@ function switchModel(input: LoopInput, models: ModelSelection, modelId: string):
  */
 async function runTurn(request: TurnRequest, allowFallback: boolean, models: ModelSelection): Promise<TurnOutcome> {
   // (the chat is not profiled, the owner 2026-12-04: an e2e user's chat falls back as anyone's does)
-  const ordered = orderForAttempt(fallbackChain(models.modelId));
+  const ordered = orderForAttempt(String(request.input.ctx.claims['cognito:groups'] ?? '').includes('e2e') ? [models.modelId] : fallbackChain(models.modelId));
   const head = ordered.at(0) ?? models.modelId;
   if (head !== models.modelId) recordFallback(models.modelId, head, 'cooldown');
   const failures: Error[] = [];
```

## Red

The recorded break replayed on this tree:

```
 × src/assistant/runtime/run.model-profile.test.ts > a run > of an e2e test user falls back along the deployment's chain, as anyone's does 13ms
 Test Files  1 failed (1)
      Tests  1 failed | 15 skipped (16)
 FAIL  src/assistant/runtime/run.model-profile.test.ts > a run > of an e2e test user falls back along the deployment's chain, as anyone's does
AssertionError: expected [ 'global.anthropic.claude-opus-5-5' ] to strictly equal [ …(6) ]
- Expected
+ Received
```

## Green

Three runs after restoring (byte-equal), one at a time.

```
 ✓ src/assistant/runtime/run.model-profile.test.ts > a run > of an e2e test user falls back along the deployment's chain, as anyone's does 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/assistant/runtime/run.model-profile.test.ts > a run > of an e2e test user falls back along the deployment's chain, as anyone's does 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/assistant/runtime/run.model-profile.test.ts > a run > of an e2e test user falls back along the deployment's chain, as anyone's does 10ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

## Reasons

- **Tests the item.** Of an e2e test user falls back along the deployment's chain, as anyone's does.
- **Real path.** The real model profile (`bedrock/model-profile.ts`) and the chat runtime (`runtime/run.ts`, `runtime/loop.ts`) over the suite's fake model chain and claims; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the chat's fallback chain is the profile's for an e2e user), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Re-recorded** by voc-eval3/1: on the train at 3a35cad73: 7.328.00 removed the stream's profiled fallback chain, so the recorded break (passing an e2e profile to fallbackChain) no longer changed anything and the test stayed green on it. The same fault, an e2e user's chat not falling back as anyone's, was made on today's code by giving an e2e user's turn no fallback; the diff above is that break. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
