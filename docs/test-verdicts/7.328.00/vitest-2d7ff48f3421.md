---
item: 7.328.00
test: voc-datalake/lib/stacks/core-e2e-group.test.ts::the e2e Cognito group > keeps its capacity fallback in the Python runtime alone, which the grant check reads (the chat is unprofiled)
digest: 34229c62a78e72ce345151b3c7fa4c1ab39b2d1d2e6b4daaf53d8f7ba3dbe366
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

The stream Lambdas' e2e capacity fallback, unused since the chat stopped asking the profile, is removed: the Python runtime keeps the one profiled chain (the e2e users' calls), which every role's grants are checked against.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/core-e2e-group.test.ts -t '^the e2e Cognito group > keeps its capacity fallback in the Python runtime alone, which the grant check reads \(the chat is unprofiled\)$'
```

Every run below is this command with `--reporter=verbose` appended: vitest's default reporter prints no line for a
fast passing test when its output is not a terminal, and the verbose one prints each test's line; it changes nothing
of what runs. The red run is the test files' whole run on the break (the same suite, no `-t`).

## Break

The stream Lambdas' profiled chain put back: `export const PROFILE_FALLBACKS` added to `lambda/stream/src/bedrock/model-profile.ts`. In my scratch tree at the train's landing-fixes commit (3a35cad73, voc-mp-work's HEAD); restored and checked byte for byte. (A break of the CDK app must still compile: the app synth's ts-node is strict, so an unused name is kept in use.)

```diff
diff --git a/voc-datalake/lambda/stream/src/bedrock/model-profile.ts b/voc-datalake/lambda/stream/src/bedrock/model-profile.ts
index 79334d9af..a62f7d168 100644
--- a/voc-datalake/lambda/stream/src/bedrock/model-profile.ts
+++ b/voc-datalake/lambda/stream/src/bedrock/model-profile.ts
@@ -45,3 +45,5 @@ export function profiledModelId(modelId: string, groups: string | undefined, sur
   logModelProfile(surface, id, profile);
   return id;
 }
+
+export const PROFILE_FALLBACKS: Readonly<Record<string, readonly string[]>> = {};
```

## Red

The test files run on this break (1 of 4 red, this one); this test's failure, at its own expectation:

```
 FAIL  lib/stacks/core-e2e-group.test.ts > the e2e Cognito group > keeps its capacity fallback in the Python runtime alone, which the grant check reads (the chat is unprofiled)
AssertionError: expected '/**\n * The e2e model profile for the…' not to match /^export const PROFILE_FALLBACKS\b/m

- Expected:
/^export const PROFILE_FALLBACKS\b/m

+ Received:
"/**
 * The e2e model profile for the stream Lambdas (since 5.63.00). MIRRORS
 * lambda/shared/model_profile.py and model_config.py's PROFILE_MODELS (lib/stacks/core-e2e-group.test.ts reads this
 * file). The Python Lambdas' capacity fallback under the profile (model_config.py's profile chain) has no copy here:
 * the chat, the one stream surface with a fallback chain, is not profiled.
 *
 * A caller in the Cognito group `e2e` (the production e2e test users) runs every model call on Haiku 5.5, whatever
 * the admin picked. The chat is not profiled (the owner, 2026-12-04): runtime/run.ts and runtime/loop.ts never ask
 * it, so an e2e user's chat runs on the deployment's chat model, as anyone's, and a live check judges the model users
 * get. The profile is derived ONLY from verified claims: `voc-chat-stream` reads the API Gateway Cognito
 * authorizer's `cognito:groups`, `voc-plan-step` the claims the conductor built after re-reading the approver's
 * groups in Cognito. Nothing in a request body can set it.
 */
import { parseGroups } from '../assistant/runtime/event.js';

const E2E_GROUP = 'e2e';
const E2E_PROFILE = 'e2e';
// (file-local: no other module names the profile type)
type ModelProfile = typeof E2E_PROFILE;

const HAIKU55 = 'global.anthropic.claude-haiku-5-5';

export const PROFILE_MODELS: Readonly<Record<ModelProfile, string>> = { e2e: HAIKU55 };

/** The profile of a caller with the verified `cognito:groups` claim `groups`, if any. */
export function profileForGroups(groups: string | undefined): ModelProfile | undefined {
  return parseGroups(groups).includes(E2E_GROUP) ? E2E_PROFILE : undefined;
}

/** `modelId`, or the profile's model when a profile applies. */
export function applyModelProfile(modelId: string, profile: ModelProfile | undefined): string {
  return profile === undefined ? modelId : PROFILE_MODELS[profile];
}

/** One structured line per run that resolved its model, so a log sweep can tell profiled runs apart. */
function logModelProfile(surface: string, modelId: string, profile: ModelProfile | undefined): void {
  if (profile === undefined) return;
  console.log(JSON.stringify({ level: 'INFO', message: 'model profile applied', surface, model_id: modelId, model_profile: profile }));
}

/** `modelId` after the profile of a caller with verified `cognito:groups` `groups` (logged when one applies). */
export function profiledModelId(modelId: string, groups: string | undefined, surface: string): string {
  const profile = profileForGroups(groups);
  const id = applyModelProfile(modelId, profile);
  logModelProfile(surface, id, profile);
  return id;
}

export const PROFILE_FALLBACKS: Readonly<Record<string, readonly string[]>> = {};
"

 ❯ lib/stacks/core-e2e-group.test.ts:56:73
     54|     // The stream Lambdas keep no profiled chain: the chat, their one …
     55|     const bedrock = join(LAMBDA, 'stream', 'src', 'bedrock');
     56|     expect(readFileSync(join(bedrock, 'model-profile.ts'), 'utf8')).no…
       |                                                                         ^
     57|     expect(readFileSync(join(bedrock, 'model-fallback.ts'), 'utf8')).n…
     58|   });


 Test Files  1 failed (1)
      Tests  1 failed | 3 passed (4)
```

## Green

Three runs of the command above after restoring the file (byte-equal), one at a time. The vitest runner ran on Node 22.23.4
(this session's PATH); the app synth the whole-app tests start ran on Node 24.22.3, the line's pin.

```
 ✓ lib/stacks/core-e2e-group.test.ts > the e2e Cognito group > keeps its capacity fallback in the Python runtime alone, which the grant check reads (the chat is unprofiled) 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ lib/stacks/core-e2e-group.test.ts > the e2e Cognito group > keeps its capacity fallback in the Python runtime alone, which the grant check reads (the chat is unprofiled) 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ lib/stacks/core-e2e-group.test.ts > the e2e Cognito group > keeps its capacity fallback in the Python runtime alone, which the grant check reads (the chat is unprofiled) 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

## Reasons

It reads the product sources the grant check depends on: the Python chain is exactly Haiku 5.5 then 4.5 and equals what the grants are checked for, and the stream code holds no profiled chain. Red when the stream chain is put back (and, separately, when the Python chain changes: also red). A source-reading test, the only kind that can pin a removal; the grants it protects are checked by the e2e group's other tests.
