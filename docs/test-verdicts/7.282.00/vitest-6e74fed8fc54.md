---
item: 7.282.00
test: voc-datalake/lambda/stream/src/assistant/runtime/run.model-profile.test.ts::a run > of an e2e test user falls back along the deployment's chain, as anyone's does
digest: 8efc298a55520dd3bd7295194c4ef0ef2ec71c0900030a317488ddebc33e8169
verdict: ACCEPT
evaluator: voc-eval/213
author: voc-mp-e/author
sha: 03eb5bfa5
tree: 4aca36de0c5ca1a4d79e1d3b4ed9dfd9e224bec4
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

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 1f718b081, the carry's base.

## Break

The chat's fallback chain is the profile's for an e2e user.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/runtime/loop.ts b/voc-datalake/lambda/stream/src/assistant/runtime/loop.ts
--- a/voc-datalake/lambda/stream/src/assistant/runtime/loop.ts
+++ b/voc-datalake/lambda/stream/src/assistant/runtime/loop.ts
@@ -202,7 +202,7 @@
  */
 async function runTurn(request: TurnRequest, allowFallback: boolean, models: ModelSelection): Promise<TurnOutcome> {
   // (the chat is not profiled, the owner 2026-12-04: an e2e user's chat falls back as anyone's does)
-  const ordered = orderForAttempt(fallbackChain(models.modelId));
+  const ordered = orderForAttempt(fallbackChain(models.modelId, String(request.input.ctx.claims['cognito:groups'] ?? '').includes('e2e') ? 'e2e' : undefined));
   const head = ordered.at(0) ?? models.modelId;
   if (head !== models.modelId) recordFallback(models.modelId, head, 'cooldown');
   const failures: Error[] = [];
```

## Red

```
     × of an e2e test user falls back along the deployment's chain, as anyone's does 13ms
 Test Files  1 failed (1)
      Tests  1 failed | 16 skipped (17)
 FAIL  src/assistant/runtime/run.model-profile.test.ts > a run > of an e2e test user falls back along the deployment's chain, as anyone's does
AssertionError: expected [ …(2) ] to strictly equal [ …(6) ]
- Expected
+ Received
-   "global.anthropic.claude-opus-5-5",
-   "global.anthropic.claude-sonnet-5-5",
-   "global.anthropic.claude-sonnet-5",
-   "global.anthropic.claude-sonnet-4-6",
 ❯ src/assistant/runtime/run.model-profile.test.ts:95:19
```

The failure is the test's own expectation, shown above.

## Green

After `loop.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/runtime/run.model-profile.test.ts > a run > of an e2e test user falls back along the deployment's chain, as anyone's does 11ms
 Test Files  1 passed (1)
      Tests  1 passed | 16 skipped (17)
```

```
 ✓ src/assistant/runtime/run.model-profile.test.ts > a run > of an e2e test user falls back along the deployment's chain, as anyone's does 10ms
 Test Files  1 passed (1)
      Tests  1 passed | 16 skipped (17)
```

```
 ✓ src/assistant/runtime/run.model-profile.test.ts > a run > of an e2e test user falls back along the deployment's chain, as anyone's does 11ms
 Test Files  1 passed (1)
      Tests  1 passed | 16 skipped (17)
```

## Reasons

- **Tests the item.** Of an e2e test user falls back along the deployment's chain, as anyone's does.
- **Real path.** The real model profile (`bedrock/model-profile.ts`) and the chat runtime (`runtime/run.ts`, `runtime/loop.ts`) over the suite's fake model chain and claims; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the chat's fallback chain is the profile's for an e2e user), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
