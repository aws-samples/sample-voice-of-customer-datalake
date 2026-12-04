---
item: 7.282.00
test: voc-datalake/lambda/stream/src/assistant/runtime/run.model-profile.test.ts::the profile model > leaves the chat on the deployment's model, and keeps every other surface on Haiku 5.5
digest: 1a2020b3fba6def3ddc4eb73c02bec1b5dc4c424a0fe396dc9914973dec9ea0d
verdict: ACCEPT
evaluator: voc-eval/202
author: voc-mp-e/author
sha: 87d34be8c
tree: 7afc98981dce3cfc6e60532e652d0d8a78173dc4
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

No surface is profiled: every e2e surface runs on the deployment's models.

```diff
diff --git a/voc-datalake/lambda/stream/src/bedrock/model-profile.ts b/voc-datalake/lambda/stream/src/bedrock/model-profile.ts
--- a/voc-datalake/lambda/stream/src/bedrock/model-profile.ts
+++ b/voc-datalake/lambda/stream/src/bedrock/model-profile.ts
@@ -38,7 +38,7 @@
 
 /** The profile of that caller on `surface`: none on a surface the profile leaves alone. */
 export function profileForSurface(groups: string | undefined, surface: string): ModelProfile | undefined {
-  return UNPROFILED_SURFACES.has(surface) ? undefined : profileForGroups(groups);
+  return undefined;
 }
 
 /** `modelId`, or the profile's model when a profile applies. */
```

## Red

```
     × leaves the chat on the deployment's model, and keeps every other surface on Haiku 5.5 5ms
 Test Files  1 failed (1)
      Tests  1 failed | 17 skipped (18)
 FAIL  src/assistant/runtime/run.model-profile.test.ts > the profile model > leaves the chat on the deployment's model, and keeps every other surface on Haiku 5.5
AssertionError: expected 'global.anthropic.claude-opus-5-5' to be 'global.anthropic.claude-haiku-5-5' // Object.is equality
Expected: "global.anthropic.claude-haiku-5-5"
Received: "global.anthropic.claude-opus-5-5"
 ❯ src/assistant/runtime/run.model-profile.test.ts:55:60
```

The failure is the test's own expectation, shown above.

## Green

After `model-profile.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/runtime/run.model-profile.test.ts > the profile model > leaves the chat on the deployment's model, and keeps every other surface on Haiku 5.5 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

```
 ✓ src/assistant/runtime/run.model-profile.test.ts > the profile model > leaves the chat on the deployment's model, and keeps every other surface on Haiku 5.5 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

```
 ✓ src/assistant/runtime/run.model-profile.test.ts > the profile model > leaves the chat on the deployment's model, and keeps every other surface on Haiku 5.5 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

## Reasons

- **Tests the item.** Leaves the chat on the deployment's model, and keeps every other surface on Haiku 5.5.
- **Real path.** The real model profile (`bedrock/model-profile.ts`) and the chat runtime (`runtime/run.ts`, `runtime/loop.ts`) over the suite's fake model chain and claims; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (no surface is profiled: every e2e surface runs on the deployment's models), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
