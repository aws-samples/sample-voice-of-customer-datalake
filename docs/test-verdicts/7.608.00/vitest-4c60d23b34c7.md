---
item: 7.608.00
test: voc-datalake/lib/app-engineering-bus-upgrade.test.ts::7.608.00's two-deploy upgrade of the engineering bus > would lose the engineering table, bucket, image repositories and log groups with the flag off instead
digest: ecf1a5451d5f3e043b197ce31b8ebceda4a96996ab18506b3abb897ffb9aafdd
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 76ca25ebf
tree: 5ad220717216015f53c0fec8b9a1dbf905f49350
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
@@ -394,3 +394,4 @@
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
 ❯ lib/app-engineering-bus-upgrade.test.ts (2 tests | 1 failed | 1 skipped) 6638ms
   ❯ 7.608.00's two-deploy upgrade of the engineering bus (2)
     × would lose the engineering table, bucket, image repositories and log groups with the flag off instead 6609ms
 Test Files  1 failed (1)
      Tests  1 failed | 1 skipped (2)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/app-engineering-bus-upgrade.test.ts > 7.608.00's two-deploy upgrade of the engineering bus > would lose the engineering table, bucket, image repositories and log groups with the flag off instead
AssertionError: expected [ +0, 1, 4 ] to strictly equal [ 1, 1, 4 ]
- Expected
+ Received
-   1,
+   0,
 ❯ lib/app-engineering-bus-upgrade.test.ts:54:70
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/app-engineering-bus-upgrade.test.ts > 7.608.00's two-deploy upgrade of the engineering bus > would lose the engineering table, bucket, image repositories and log groups with the flag off instead 6678ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ lib/app-engineering-bus-upgrade.test.ts > 7.608.00's two-deploy upgrade of the engineering bus > would lose the engineering table, bucket, image repositories and log groups with the flag off instead 6814ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ lib/app-engineering-bus-upgrade.test.ts > 7.608.00's two-deploy upgrade of the engineering bus > would lose the engineering table, bucket, image repositories and log groups with the flag off instead 6744ms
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
