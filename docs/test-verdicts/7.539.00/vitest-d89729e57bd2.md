---
item: 7.539.00
test: voc-datalake/lib/stacks/processing-stack-retention-saved-links.test.ts::the retention worker and default's saved review links > reads and de-identifies a workspace partition's keys and link only, in its migration policy
digest: 51f866d339c12a9d767e9d692d067367181d07919ad9b678286252198cdf0427
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: e95dcaafd
tree: 4034907de5b3e6d5f5af6726b802980e64e93a5b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, before M3's first real run (decided 2026-12-10, 7.533.00's Named, not fixed): while M3's freeze row stands and its mark names default, the deployment's erasure by email reaches default's saved review link rows (step 5's review-links route saves each deployment link it routes, whole, for M4's rollback). So no erasure passes them by, whatever the hold does, and a rollback never writes an erased address back from them.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/processing-stack-retention-saved-links.test.ts -t '^the retention worker and default'"'"'s saved review links > reads and de-identifies a workspace partition'"'"'s keys and link only, in its migration policy$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake` of a scratch tree whose `voc-datalake` was made equal to train 41's frozen tip (the `tree` above), recorded at e95dcaafd.

## Break

The grant no longer requires a GetItem to name its attributes, so one with no projection would read the whole row.

```diff
diff --git a/voc-datalake/lib/utils/workspace-resolution-grants.ts b/voc-datalake/lib/utils/workspace-resolution-grants.ts
--- a/voc-datalake/lib/utils/workspace-resolution-grants.ts
+++ b/voc-datalake/lib/utils/workspace-resolution-grants.ts
@@ -238,7 +238,7 @@
       // an update limited to these attributes never reads the whole row back (ALL_OLD, ALL_NEW)
       StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES', 'dynamodb:ReturnValues': ['NONE'] },
       // and a GetItem names its attributes: without a projection ForAllValues would pass and the whole row be read
-      Null: { 'dynamodb:Attributes': 'false' },
+      // voc-eval break: the projection condition dropped
     },
   });
 }
```

## Red

```
     × reads and de-identifies a workspace partition's keys and link only, in its migration policy 11ms
 Test Files  1 failed (1)
      Tests  1 failed (1)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/processing-stack-retention-saved-links.test.ts > the retention worker and default's saved review links > reads and de-identifies a workspace partition's keys and link only, in its migration policy
AssertionError: expected [ [ 'dynamodb:GetItem', …(1) ], …(1) ] to strictly equal [ [ 'dynamodb:GetItem', …(1) ], …(1) ]
- Expected
+ Received
-     "Null": {
-       "dynamodb:Attributes": "false",
-     },
 ❯ lib/stacks/processing-stack-retention-saved-links.test.ts:28:53
```

The failure is the test's own expectation, shown above.

## Green

After `workspace-resolution-grants.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ lib/stacks/processing-stack-retention-saved-links.test.ts > the retention worker and default's saved review links > reads and de-identifies a workspace partition's keys and link only, in its migration policy 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 0 skipped (1)
```

```
 ✓ lib/stacks/processing-stack-retention-saved-links.test.ts > the retention worker and default's saved review links > reads and de-identifies a workspace partition's keys and link only, in its migration policy 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 0 skipped (1)
```

```
 ✓ lib/stacks/processing-stack-retention-saved-links.test.ts > the retention worker and default's saved review links > reads and de-identifies a workspace partition's keys and link only, in its migration policy 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 0 skipped (1)
```

## Reasons

- **Tests the item.** Reads and de-identifies a workspace partition's keys and link only, in its migration policy.
- **Real path.** The real retention stacks synthesized (lib/stacks/retention-worker.ts and lib/utils/workspace-resolution-grants.ts) and the worker's IAM statements read from the template; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the grant no longer requires a GetItem to name its attributes, so one with no projection would read the whole row), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
