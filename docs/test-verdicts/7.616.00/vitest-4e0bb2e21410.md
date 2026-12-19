---
item: 7.616.00
test: voc-datalake/lib/stacks/engineering-fable-retention-models.test.ts::the synth-time warning for models never checked under aws_review > warns of the web search models (on by default), naming each, how the others were checked and the ways out
digest: 7f3b5713edfd44636842049186ecc07a90bbfc2a3d5f5410bb9851531682ec24
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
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

A deployment administrator can run the six judgement seats on Fable 5.2, off by default and only where the account's retention allows it; native Fable's follow-ups: the run and start dialogs grey Fab…

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/engineering-fable-retention-models.test.ts -t '^the synth-time warning for models never checked under aws_review > warns of the web search models \(on by default\), naming each, how the others were checked and the ways out$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The web search models are not warned of.

```diff
diff --git a/voc-datalake/lib/stacks/engineering-fable-retention.ts b/voc-datalake/lib/stacks/engineering-fable-retention.ts
--- a/voc-datalake/lib/stacks/engineering-fable-retention.ts
+++ b/voc-datalake/lib/stacks/engineering-fable-retention.ts
@@ -274,7 +274,7 @@
   const checked = checkedModels();
   const voice = voiceSettings(stack);
   const granted: [string, readonly string[], string][] = [
-    ['webSearch', features.webSearchModels ? WEB_SEARCH_MODELS : [],
+    ['webSearch', [],
       'disable the web reviews plugin (pluginStatus.web_reviews false in cdk.context.json; its web search reads with them)'],
     ['voicePersonas', voice === undefined ? [] : [voice.modelId], 'deploy with -c voicePersonas=false'],
     ['customModels', stackCustomModels(stack).map((model) => model.id), 'drop them from -c customModels'],
```

## Red

```
     × warns of the web search models (on by default), naming each, how the others were checked and the ways out 11ms
 Test Files  1 failed (1)
      Tests  1 failed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/engineering-fable-retention-models.test.ts > the synth-time warning for models never checked under aws_review > warns of the web search models (on by default), naming each, how the others were checked and the ways out
AssertionError: expected [] to strictly equal [ 'voc:awsReviewUnchecked:webSearch' ]
- Expected
+ Received
- [
-   "voc:awsReviewUnchecked:webSearch",
- ]
+ []
 ❯ lib/stacks/engineering-fable-retention-models.test.ts:457:83
```

## Green

After `engineering-fable-retention.ts` was copied back and compared byte-identical, three runs:

```
 ✓ lib/stacks/engineering-fable-retention-models.test.ts > the synth-time warning for models never checked under aws_review > warns of the web search models (on by default), naming each, how the others were checked and the ways out 426ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-retention-models.test.ts > the synth-time warning for models never checked under aws_review > warns of the web search models (on by default), naming each, how the others were checked and the ways out 390ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-retention-models.test.ts > the synth-time warning for models never checked under aws_review > warns of the web search models (on by default), naming each, how the others were checked and the ways out 477ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

## Reasons

- **Tests the item.** Warns of the web search models (on by default), naming each, how the others were checked and the ways out.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the web search models are not warned of), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28) at e25cf6149 with 7.616.00 in the tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
