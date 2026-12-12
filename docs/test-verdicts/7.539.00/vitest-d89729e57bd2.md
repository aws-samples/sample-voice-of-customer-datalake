---
item: 7.539.00
test: voc-datalake/lib/stacks/processing-stack-retention-saved-links.test.ts::the retention worker and default's saved review links > reads and de-identifies a workspace partition's keys and link only, in its migration policy
digest: feff683695528b10792d8c19ae5554c980072319a032a87a76f7caed390d9bf6
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: 0cee5f603
tree: 2dbe9b42f5ba5ab2a27cd0eecf40c5d7b059cf1b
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
   → expected [ [ 'dynamodb:GetItem', …(1) ], …(1) ] to strictly equal [ [ 'dynamodb:GetItem', …(1) ], …(1) ]
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/processing-stack-retention-saved-links.test.ts > the retention worker and default's saved review links > reads and de-identifies a workspace partition's keys and link only, in its migration policy
AssertionError: expected [ [ 'dynamodb:GetItem', …(1) ], …(1) ] to strictly equal [ [ 'dynamodb:GetItem', …(1) ], …(1) ]
- Expected
+ Received
     28|     expect([statement.Action, statement.Condition]).toStrictEqual([
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ lib/stacks/processing-stack-retention-saved-links.test.ts > the retention worker and default's saved review links > reads and de-identifies a workspace partition's keys and link only, in its migration policy 5ms
Test Files  1 passed (1)
Tests  1 passed (1)
```

```
✓ lib/stacks/processing-stack-retention-saved-links.test.ts > the retention worker and default's saved review links > reads and de-identifies a workspace partition's keys and link only, in its migration policy 5ms
Test Files  1 passed (1)
Tests  1 passed (1)
```

```
✓ lib/stacks/processing-stack-retention-saved-links.test.ts > the retention worker and default's saved review links > reads and de-identifies a workspace partition's keys and link only, in its migration policy 5ms
Test Files  1 passed (1)
Tests  1 passed (1)
```

## Reasons

- **Tests the item.** Reads and de-identifies a workspace partition's keys and link only, in its migration policy.
- **Real path.** The real retention stacks synthesized (lib/stacks/retention-worker.ts and lib/utils/workspace-resolution-grants.ts) and the worker's IAM statements read from the template; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the grant no longer requires a GetItem to name its attributes, so one with no projection would read the whole row), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (train 47's (A): M3-2's conftest moved its digest, and the carry that took it was reverted): the Break above, applied again, and its Red and Green are that run's, in a scratch tree equal to 688a5a0a4.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.539.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 2dbe9b42 at 0cee5f603 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
