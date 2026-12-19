---
item: 7.608.00
test: voc-datalake/lib/app-engineering-bus-upgrade.test.ts::7.608.00's two-deploy upgrade of the engineering bus > would lose the engineering table, bucket, image repositories and log groups with the flag off instead
digest: 85dda55e6037ca55eceb319969afd20d5dd8d04085d4d496254b57a8e053656c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 243444ff4c3751aeb0bdd501a5eb4e780fb693d0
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

The engineering model plan's part B, the plan check (train 61; voc-lead's 17:49: option P, the plan as a record, at most two returns to the planner, then a person).

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/app-engineering-bus-upgrade.test.ts -t '^7\.608\.00'"'"'s two-deploy upgrade of the engineering bus > would lose the engineering table, bucket, image repositories and log groups with the flag off instead$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of 7.608.00's landing fixes, 76ca25ebf (tree 5ad22071), the gate's own pinned command. The author's tree was not edited.

## Break

VocCoreStack builds the voc-engineering table whatever -c engineeringAgents says (same logical id; the public property still set only with the flag, so nothing downstream changes), so the flag-off template no longer removes it. In the scratch tree:

```diff
--- a/voc-datalake/lib/stacks/core-stack.ts
+++ b/voc-datalake/lib/stacks/core-stack.ts
@@ -403,3 +403,4 @@
-    if (engineeringAgentsEnabled(this)) {
-      this.engineeringTable = this.createEncryptedTable('EngineeringTable', 'voc-engineering');
-    }
+    const engineeringTable = this.createEncryptedTable('EngineeringTable', 'voc-engineering');  // voc-eval2 break
+    if (engineeringAgentsEnabled(this)) {
+      this.engineeringTable = engineeringTable;  // voc-eval2 break
+    }
```

## Red

```
 ❯ lib/app-engineering-bus-upgrade.test.ts (2 tests | 1 failed | 1 skipped) 3857ms
   ❯ 7.608.00's two-deploy upgrade of the engineering bus (2)
     × would lose the engineering table, bucket, image repositories and log groups with the flag off instead 3823ms
 Test Files  1 failed (1)
      Tests  1 failed | 1 skipped (2)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/app-engineering-bus-upgrade.test.ts > 7.608.00's two-deploy upgrade of the engineering bus > would lose the engineering table, bucket, image repositories and log groups with the flag off instead
AssertionError: expected [ +0, 1, 4, 14 ] to strictly equal [ 1, 1, 4, 14 ]
- Expected
+ Received
-   1,
+   0,
 ❯ lib/app-engineering-bus-upgrade.test.ts:62:8
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/app-engineering-bus-upgrade.test.ts > 7.608.00's two-deploy upgrade of the engineering bus > would lose the engineering table, bucket, image repositories and log groups with the flag off instead 3976ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ lib/app-engineering-bus-upgrade.test.ts > 7.608.00's two-deploy upgrade of the engineering bus > would lose the engineering table, bucket, image repositories and log groups with the flag off instead 3882ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ lib/app-engineering-bus-upgrade.test.ts > 7.608.00's two-deploy upgrade of the engineering bus > would lose the engineering table, bucket, image repositories and log groups with the flag off instead 3896ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

## Reasons

- **tests_item**: the test pins one of 7.608.00's bus-policy landing fix's rules, the one the break above breaks (vocCoreStack builds the voc-engineering table whatever -c engineeringAgents says (same logical id; the public property still set only with the flag, so nothing downstream changes), so the flag-off template no longer removes it).
- **real_path**: it drives the product's own code (core-stack.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: expect([removed(Core, Table).length, removed(Core, Bucket).length, removed(Processing, ECR).length]).toStrictEqual([1, 1, 4]) gets [0, 1, 4]
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree bdd6e0f8 at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
