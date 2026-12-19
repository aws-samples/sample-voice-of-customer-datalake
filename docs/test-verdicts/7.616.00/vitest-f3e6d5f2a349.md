---
item: 7.616.00
test: voc-datalake/lib/stacks/engineering-fable-retention-models.test.ts::every Bedrock grant of a deployment with the retention resource > names one model each, and every one is in AWS_REVIEW_CHECKED or AWS_REVIEW_NOT_CHECKED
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/engineering-fable-retention-models.test.ts -t '^every Bedrock grant of a deployment with the retention resource > names one model each, and every one is in AWS_REVIEW_CHECKED or AWS_REVIEW_NOT_CHECKED$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

A granted web search model is in no list.

```diff
diff --git a/voc-datalake/lib/stacks/engineering-fable-retention.ts b/voc-datalake/lib/stacks/engineering-fable-retention.ts
--- a/voc-datalake/lib/stacks/engineering-fable-retention.ts
+++ b/voc-datalake/lib/stacks/engineering-fable-retention.ts
@@ -167,7 +167,6 @@
   'openai.gpt-5.6-terra': MANTLE_UNCHECKED,
   'openai.gpt-5.6-sol': MANTLE_UNCHECKED,
   'openai.gpt-5.5': MANTLE_UNCHECKED,
-  'openai.gpt-5.4': MANTLE_UNCHECKED,
 };
 
 /** {@link FABLE_RETENTION_SENTENCE} for `region`. */
```

## Red

```
     × names one model each, and every one is in AWS_REVIEW_CHECKED or AWS_REVIEW_NOT_CHECKED 6287ms
 Test Files  1 failed (1)
      Tests  1 failed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/engineering-fable-retention-models.test.ts > every Bedrock grant of a deployment with the retention resource > names one model each, and every one is in AWS_REVIEW_CHECKED or AWS_REVIEW_NOT_CHECKED
AssertionError: expected [ …(2) ] to strictly equal []
- Expected
+ Received
- []
+ [
+   "openai.gpt-5.4 (granted by VocApiStack/SettingsLambdaRoleDefaultPolicy5A7A3024 (bedrock-mantle:CreateInference)) was never checked under aws_review (AWS_REVIEW_CHECKED, lib/stacks/engineering-fable-retention.ts): under that mode Bedrock invokes only models that support it, account-wide in the r
+   "openai.gpt-5.4 (granted by VocIngestionStack/IngestorRoleWebReviewsDefaultPolicyFFB27F1B (bedrock-mantle:CreateInference)) was never checked under aws_review (AWS_REVIEW_CHECKED, lib/stacks/engineering-fable-retention.ts): under that mode Bedrock invokes only models that support it, account-wid
+ ]
 ❯ lib/stacks/engineering-fable-retention-models.test.ts:599:45
```

## Green

After `engineering-fable-retention.ts` was copied back and compared byte-identical, three runs:

```
 ✓ lib/stacks/engineering-fable-retention-models.test.ts > every Bedrock grant of a deployment with the retention resource > names one model each, and every one is in AWS_REVIEW_CHECKED or AWS_REVIEW_NOT_CHECKED 6098ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-retention-models.test.ts > every Bedrock grant of a deployment with the retention resource > names one model each, and every one is in AWS_REVIEW_CHECKED or AWS_REVIEW_NOT_CHECKED 6181ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-retention-models.test.ts > every Bedrock grant of a deployment with the retention resource > names one model each, and every one is in AWS_REVIEW_CHECKED or AWS_REVIEW_NOT_CHECKED 6139ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

## Reasons

- **Tests the item.** Names one model each, and every one is in AWS_REVIEW_CHECKED or AWS_REVIEW_NOT_CHECKED.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a granted web search model is in no list), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28) at e25cf6149 with 7.616.00 in the tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
