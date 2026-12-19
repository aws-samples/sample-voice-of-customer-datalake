---
item: 7.616.00
test: voc-datalake/lib/stacks/engineering-fable-retention-models.test.ts::the synth-time warning for models never checked under aws_review > warns switched off too: the account may already be at aws_review, which turning the switch off never lowers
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/engineering-fable-retention-models.test.ts -t '^the synth-time warning for models never checked under aws_review > warns switched off too: the account may already be at aws_review, which turning the switch off never lowers$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

Switched off, the warning says the deployment sets the mode.

```diff
diff --git a/voc-datalake/lib/stacks/engineering-fable-retention.ts b/voc-datalake/lib/stacks/engineering-fable-retention.ts
--- a/voc-datalake/lib/stacks/engineering-fable-retention.ts
+++ b/voc-datalake/lib/stacks/engineering-fable-retention.ts
@@ -270,7 +270,7 @@
 export function warnAwsReviewUnchecked(stack: cdk.Stack, roles: readonly string[],
   features: { readonly webSearchModels: boolean }): string[] {
   if (!engineeringAgentsEnabled(stack) || !fableRetentionApplies(stack, roles)) return [];
-  const on = fableRetentionOn(stack);
+  const on = true; // voc-eval break
   const checked = checkedModels();
   const voice = voiceSettings(stack);
   const granted: [string, readonly string[], string][] = [
```

## Red

```
     × warns switched off too: the account may already be at aws_review, which turning the switch off never lowers 294ms
 Test Files  1 failed (1)
      Tests  1 failed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/engineering-fable-retention-models.test.ts > the synth-time warning for models never checked under aws_review > warns switched off too: the account may already be at aws_review, which turning the switch off never lowers
AssertionError: This deployment sets this account's Bedrock data retention in the region to aws_review (-c engineeringFableRetention), under which Bedrock invokes only models that support it; it grants models that no aws_review check has covered: openai.gpt-5.6-luna, openai.gpt-5.6-terra, openai.gpt
- Expected
+ Received
- true
+ false
 ❯ lib/stacks/engineering-fable-retention-models.test.ts:495:111
```

## Green

After `engineering-fable-retention.ts` was copied back and compared byte-identical, three runs:

```
 ✓ lib/stacks/engineering-fable-retention-models.test.ts > the synth-time warning for models never checked under aws_review > warns switched off too: the account may already be at aws_review, which turning the switch off never lowers 309ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-retention-models.test.ts > the synth-time warning for models never checked under aws_review > warns switched off too: the account may already be at aws_review, which turning the switch off never lowers 324ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-retention-models.test.ts > the synth-time warning for models never checked under aws_review > warns switched off too: the account may already be at aws_review, which turning the switch off never lowers 298ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

## Reasons

- **Tests the item.** Warns switched off too: the account may already be at aws_review, which turning the switch off never lowers.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (switched off, the warning says the deployment sets the mode), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28) at e25cf6149 with 7.616.00 in the tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
