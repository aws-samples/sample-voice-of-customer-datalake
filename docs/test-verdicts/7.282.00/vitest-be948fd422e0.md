---
item: 7.282.00
test: voc-datalake/lambda/stream/src/assistant/runtime/run.model-profile.test.ts::the profile model > logs one structured line only when a profile applies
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/runtime/run.model-profile.test.ts -t '^the profile model > logs one structured line only when a profile applies$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 1f718b081, the carry's base.

## Break

No caller is profiled: every e2e surface runs on the deployment's models.

```diff
diff --git a/voc-datalake/lambda/stream/src/bedrock/model-profile.ts b/voc-datalake/lambda/stream/src/bedrock/model-profile.ts
--- a/voc-datalake/lambda/stream/src/bedrock/model-profile.ts
+++ b/voc-datalake/lambda/stream/src/bedrock/model-profile.ts
@@ -25,7 +25,7 @@
 
 /** The profile of a caller with the verified `cognito:groups` claim `groups`, if any. */
 export function profileForGroups(groups: string | undefined): ModelProfile | undefined {
-  return parseGroups(groups).includes(E2E_GROUP) ? E2E_PROFILE : undefined;
+  return undefined;
 }
 
 /** `modelId`, or the profile's model when a profile applies. */
```

## Red

```
     × logs one structured line only when a profile applies 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 17 skipped (18)
 FAIL  src/assistant/runtime/run.model-profile.test.ts > the profile model > logs one structured line only when a profile applies
AssertionError: expected 'global.anthropic.claude-opus-5-5' to be 'global.anthropic.claude-haiku-5-5' // Object.is equality
Expected: "global.anthropic.claude-haiku-5-5"
Received: "global.anthropic.claude-opus-5-5"
 ❯ src/assistant/runtime/run.model-profile.test.ts:64:60
```

The failure is the test's own expectation, shown above.

## Green

After `model-profile.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/runtime/run.model-profile.test.ts > the profile model > logs one structured line only when a profile applies 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

```
 ✓ src/assistant/runtime/run.model-profile.test.ts > the profile model > logs one structured line only when a profile applies 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

```
 ✓ src/assistant/runtime/run.model-profile.test.ts > the profile model > logs one structured line only when a profile applies 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

## Reasons

- **Tests the item.** Logs one structured line only when a profile applies.
- **Real path.** The real model profile (`bedrock/model-profile.ts`) and the chat runtime (`runtime/run.ts`, `runtime/loop.ts`) over the suite's fake model chain and claims; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (no caller is profiled: every e2e surface runs on the deployment's models), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
