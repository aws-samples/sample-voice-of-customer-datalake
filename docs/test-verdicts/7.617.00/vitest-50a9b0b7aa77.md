---
item: 7.617.00
test: voc-datalake/lib/stacks/engineering-fable-retention-models.test.ts::every Bedrock grant of a deployment with the retention resource > warns at synth, in a region no check ran in, of the region, the web search models and Nova Sonic
digest: 7f3b5713edfd44636842049186ecc07a90bbfc2a3d5f5410bb9851531682ec24
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e
sha: 243444ff4
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A workspace's product agents run in it, each run reading its own workspace and acting as its owner, woken by a registry of the workspaces with an agent on. Fable 5.2's price is read from the AWS Pric…

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/engineering-fable-retention-models.test.ts -t '^every Bedrock grant of a deployment with the retention resource > warns at synth, in a region no check ran in, of the region, the web search models and Nova Sonic$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The synth never warns of Nova Sonic, whatever the voice relay grants.

```diff
diff --git a/voc-datalake/lib/stacks/engineering-fable-retention.ts b/voc-datalake/lib/stacks/engineering-fable-retention.ts
--- a/voc-datalake/lib/stacks/engineering-fable-retention.ts
+++ b/voc-datalake/lib/stacks/engineering-fable-retention.ts
@@ -276,7 +276,7 @@
   const granted: [string, readonly string[], string][] = [
     ['webSearch', features.webSearchModels ? WEB_SEARCH_MODELS : [],
       'disable the web reviews plugin (pluginStatus.web_reviews false in cdk.context.json; its web search reads with them)'],
-    ['voicePersonas', voice === undefined ? [] : [voice.modelId], 'deploy with -c voicePersonas=false'],
+    ['voicePersonas', [], 'deploy with -c voicePersonas=false'], // voc-eval break
     ['customModels', stackCustomModels(stack).map((model) => model.id), 'drop them from -c customModels'],
   ];
   const warnings = granted.map(([feature, models, turnOff]) => {
```

## Red

```
     × warns at synth, in a region no check ran in, of the region, the web search models and Nova Sonic 8455ms
 Test Files  1 failed (1)
      Tests  1 failed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/engineering-fable-retention-models.test.ts > every Bedrock grant of a deployment with the retention resource > warns at synth, in a region no check ran in, of the region, the web search models and Nova Sonic
AssertionError: expected [ …(2) ] to strictly equal [ …(3) ]
- Expected
+ Received
-   "voc:awsReviewUnchecked:voicePersonas",
 ❯ lib/stacks/engineering-fable-retention-models.test.ts:605:17
```

## Green

After `engineering-fable-retention.ts` was copied back and compared byte-identical, three runs:

```
 ✓ lib/stacks/engineering-fable-retention-models.test.ts > every Bedrock grant of a deployment with the retention resource > warns at synth, in a region no check ran in, of the region, the web search models and Nova Sonic 6882ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-retention-models.test.ts > every Bedrock grant of a deployment with the retention resource > warns at synth, in a region no check ran in, of the region, the web search models and Nova Sonic 6785ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-retention-models.test.ts > every Bedrock grant of a deployment with the retention resource > warns at synth, in a region no check ran in, of the region, the web search models and Nova Sonic 7100ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

## Reasons

- **Tests the item.** Warns at synth, in a region no check ran in, of the region, the web search models and Nova Sonic.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the synth never warns of Nova Sonic, whatever the voice relay grants), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's test titles, 12-19 15:31) at 243444ff4 with 7.617.00's tree.
