---
item: 7.616.00
test: voc-datalake/lib/stacks/engineering-fable-retention-models.test.ts::every Bedrock grant of a deployment with the retention resource > is read from a synth that has the resource and grants every family of models
digest: cde7505bb4eb5c71965fd24eb7cfd8b772d0d33d91f414cfdccd92e2845c7f19
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/engineering-fable-retention-models.test.ts -t '^every Bedrock grant of a deployment with the retention resource > is read from a synth that has the resource and grants every family of models$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The retention resource is made under another type.

```diff
diff --git a/voc-datalake/lib/stacks/engineering-fable-retention.ts b/voc-datalake/lib/stacks/engineering-fable-retention.ts
--- a/voc-datalake/lib/stacks/engineering-fable-retention.ts
+++ b/voc-datalake/lib/stacks/engineering-fable-retention.ts
@@ -416,7 +416,7 @@
   acknowledgeNag(provider.node.findChild('framework-onEvent'), cdkCustomResourceSuppressions);
   const resource = new cdk.CustomResource(scope, 'FableRetention', {
     serviceToken: provider.serviceToken,
-    resourceType: FABLE_RETENTION_TYPE,
+    resourceType: 'Custom::FableRetentionNamedOtherwise', // voc-eval break
     properties: {
       region: stack.region,
       setMode: setMode ? 'true' : 'false',
```

## Red

```
     × is read from a synth that has the resource and grants every family of models 9372ms
 Test Files  1 failed (1)
      Tests  1 failed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/engineering-fable-retention-models.test.ts > every Bedrock grant of a deployment with the retention resource > is read from a synth that has the resource and grants every family of models
AssertionError: the all-features synth has the retention resource: expected [] to have a length of 1 but got +0
- Expected
+ Received
- 1
+ 0
 ❯ lib/stacks/engineering-fable-retention-models.test.ts:591:76
```

## Green

After `engineering-fable-retention.ts` was copied back and compared byte-identical, three runs:

```
 ✓ lib/stacks/engineering-fable-retention-models.test.ts > every Bedrock grant of a deployment with the retention resource > is read from a synth that has the resource and grants every family of models 9068ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-retention-models.test.ts > every Bedrock grant of a deployment with the retention resource > is read from a synth that has the resource and grants every family of models 8492ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-retention-models.test.ts > every Bedrock grant of a deployment with the retention resource > is read from a synth that has the resource and grants every family of models 7345ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

## Reasons

- **Tests the item.** Is read from a synth that has the resource and grants every family of models.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the retention resource is made under another type), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28) at e25cf6149 with 7.616.00 in the tree.
