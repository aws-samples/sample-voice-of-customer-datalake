---
item: 7.617.00
test: voc-datalake/lib/stacks/engineering-fable-price.test.ts::Fable 5.2's price read at deploy > is not made under -c inferenceScope=eu: no resource, no record, no variable anywhere
digest: 15fec1ad980bac63185df7420137b72aaffd094e0ecd570ea2f6526bd9996595
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e
sha: 956c28fc7
tree: 8e1f81c183e76440024dc8e7201293b674185a81
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item



## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/engineering-fable-price.test.ts -t '^Fable 5\.2'"'"'s price read at deploy > is not made under -c inferenceScope=eu: no resource, no record, no variable anywhere$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The resource is made under -c inferenceScope=eu.

```diff
diff --git a/voc-datalake/lib/stacks/engineering-fable-price.ts b/voc-datalake/lib/stacks/engineering-fable-price.ts
--- a/voc-datalake/lib/stacks/engineering-fable-price.ts
+++ b/voc-datalake/lib/stacks/engineering-fable-price.ts
@@ -97,7 +97,7 @@
  * (engineering-fable-retention.ts `fableRetentionApplies`).
  */
 export function addFablePrice(scope: Construct, props: FablePriceProps): Record<string, string> {
-  if (!fableRetentionApplies(scope, props.roles)) return {};
+  if (!fableRetentionApplies(scope, props.roles) && scope.node.tryGetContext('inferenceScope') !== 'eu') return {}; // voc-eval break
   const stack = cdk.Stack.of(scope);
   const recordName = fablePriceParameterName(props.parameterPrefix);
   const retry = agreementRetry(scope);
```

## Red

```
     × is not made under -c inferenceScope=eu: no resource, no record, no variable anywhere 6162ms
 Test Files  1 failed (1)
      Tests  1 failed | 16 skipped (17)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/engineering-fable-price.test.ts > Fable 5.2's price read at deploy > is not made under -c inferenceScope=eu: no resource, no record, no variable anywhere
AssertionError: expected [ 'Custom::FablePrice', …(2) ] to strictly equal []
- Expected
+ Received
- []
+ [
+   "Custom::FablePrice",
+   "engineering-fable/price-read",
+   "ENGINEERING_MODEL_PRICE_READ",
+ ]
 ❯ lib/stacks/engineering-fable-price.test.ts:181:47
```

## Green

After `engineering-fable-price.ts` was copied back and compared byte-identical, three runs:

```
 ✓ lib/stacks/engineering-fable-price.test.ts > Fable 5.2's price read at deploy > is not made under -c inferenceScope=eu: no resource, no record, no variable anywhere 6904ms
 Test Files  1 passed (1)
      Tests  1 passed | 16 skipped (17)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-price.test.ts > Fable 5.2's price read at deploy > is not made under -c inferenceScope=eu: no resource, no record, no variable anywhere 6625ms
 Test Files  1 passed (1)
      Tests  1 passed | 16 skipped (17)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-price.test.ts > Fable 5.2's price read at deploy > is not made under -c inferenceScope=eu: no resource, no record, no variable anywhere 6535ms
 Test Files  1 passed (1)
      Tests  1 passed | 16 skipped (17)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

## Reasons

- **Tests the item.** Is not made under -c inferenceScope=eu: no resource, no record, no variable anywhere.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the resource is made under -c inferenceScope=eu), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.625.00 (at 956c28fc7, tree 8e1f81c1): train 7.625.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
