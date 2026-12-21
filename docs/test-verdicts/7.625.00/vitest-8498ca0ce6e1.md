---
item: 7.625.00
test: voc-datalake/lambda/stream/src/plan-step/handler.model-check.test.ts::the plan step's model check read > reads the verdicts through the client and table its agent_worker pick reads
digest: 4437cb11a1bd361e66d765f00c9e7d95665c8a01029eecd9b3d7f1e6e179e3f0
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/plan-step/handler.model-check.test.ts -t '^the plan step'"'"'s model check read > reads the verdicts through the client and table its agent_worker pick reads$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (956c28fc7 with 7.625.00's first parts applied, unstaged: S3's hand-over 2 and voc-mp-d's -7621-2 and -7625-4) at 956c28fc7da744168f48f4d877bf66b90526081d (tree 8e1f81c1), the gate's own pinned command. The author's tree was not edited.

## Break

The plan step reads the model check's verdicts from no table instead of the aggregates table its model pick reads. In the scratch tree:

```diff
--- a/voc-datalake/lambda/stream/src/plan-step/handler.ts
+++ b/voc-datalake/lambda/stream/src/plan-step/handler.ts
@@ -69,1 +69,1 @@
-  checkVerdicts: () => checkVerdicts(docClient, AGGREGATES_TABLE),
+  checkVerdicts: () => checkVerdicts(docClient, ''),
```

## Red

```
 ❯ src/plan-step/handler.model-check.test.ts (1 test | 1 failed) 999ms
   ❯ the plan step's model check read (1)
     × reads the verdicts through the client and table its agent_worker pick reads 998ms
 Test Files  1 failed (1)
      Tests  1 failed (1)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/plan-step/handler.model-check.test.ts > the plan step's model check read > reads the verdicts through the client and table its agent_worker pick reads
AssertionError: expected [ true, '', 'voc-aggregates-x' ] to strictly equal [ true, 'voc-aggregates-x', …(1) ]
- Expected
+ Received
-   "voc-aggregates-x",
+   "",
 ❯ src/plan-step/handler.model-check.test.ts:29:8
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/plan-step/handler.model-check.test.ts > the plan step's model check read > reads the verdicts through the client and table its agent_worker pick reads 395ms
 Test Files  1 passed (1)
      Tests  1 passed (1)
```

```
 ✓ src/plan-step/handler.model-check.test.ts > the plan step's model check read > reads the verdicts through the client and table its agent_worker pick reads 418ms
 Test Files  1 passed (1)
      Tests  1 passed (1)
```

```
 ✓ src/plan-step/handler.model-check.test.ts > the plan step's model check read > reads the verdicts through the client and table its agent_worker pick reads 425ms
 Test Files  1 passed (1)
      Tests  1 passed (1)
```

## Reasons

- **tests_item**: the test pins one of 7.625.00 (S3: the engineering runs and the plan step read the model check)'s rules, the one the break above breaks (the plan step reads the model check's verdicts from no table instead of the aggregates table its model pick reads).
- **real_path**: it drives the product's own code (handler.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
