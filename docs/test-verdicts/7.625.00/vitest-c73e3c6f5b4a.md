---
item: 7.625.00
test: voc-datalake/lib/stacks/engineering-start-model-check.test.ts::the model check at an engineering run's start > names the table to the start alone: the supervisor reads no check, in its environment or its role
digest: f4a40faf9efdfc0a10c3f41ab34f5476e769e31da486f9213f5cfd2591334554
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: 956c28fc7da744168f48f4d877bf66b90526081d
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

The agents read the model check too: a plan step and an engineering run start only on a model the deployment can call, falling within its family to one that passes, and are refused in the check's wor…

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/engineering-start-model-check.test.ts -t '^the model check at an engineering run'"'"'s start > names the table to the start alone: the supervisor reads no check, in its environment or its role$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (956c28fc7 with 7.625.00's first parts applied, unstaged: S3's hand-over 2 and voc-mp-d's -7621-2 and -7625-4) at 956c28fc7da744168f48f4d877bf66b90526081d (tree 8e1f81c1), the gate's own pinned command. The author's tree was not edited.

## Break

The start function is no longer told the model check's table, so a start cannot read the check. In the scratch tree:

```diff
--- a/voc-datalake/lib/stacks/engineering-start.ts
+++ b/voc-datalake/lib/stacks/engineering-start.ts
@@ -185,1 +185,1 @@
-      AGGREGATES_TABLE: props.aggregatesTable.tableName,
+
```

## Red

```
 ❯ lib/stacks/engineering-start-model-check.test.ts (2 tests | 1 failed | 1 skipped) 3642ms
   ❯ the model check at an engineering run's start (2)
     × names the table to the start alone: the supervisor reads no check, in its environment or its role 10ms
 Test Files  1 failed (1)
      Tests  1 failed | 1 skipped (2)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/engineering-start-model-check.test.ts > the model check at an engineering run's start > names the table to the start alone: the supervisor reads no check, in its environment or its role
AssertionError: expected [ false, false, false ] to strictly equal [ true, false, false ]
- Expected
+ Received
-   true,
+   false,
 ❯ lib/stacks/engineering-start-model-check.test.ts:33:81
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/engineering-start-model-check.test.ts > the model check at an engineering run's start > names the table to the start alone: the supervisor reads no check, in its environment or its role 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ lib/stacks/engineering-start-model-check.test.ts > the model check at an engineering run's start > names the table to the start alone: the supervisor reads no check, in its environment or its role 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ lib/stacks/engineering-start-model-check.test.ts > the model check at an engineering run's start > names the table to the start alone: the supervisor reads no check, in its environment or its role 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

## Reasons

- **tests_item**: the test pins one of 7.625.00 (S3: the engineering runs and the plan step read the model check)'s rules, the one the break above breaks (the start function is no longer told the model check's table, so a start cannot read the check).
- **real_path**: it drives the product's own code (engineering-start.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
