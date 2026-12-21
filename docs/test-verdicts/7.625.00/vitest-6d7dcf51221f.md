---
item: 7.625.00
test: voc-datalake/frontend/src/api/client.modelCheck.test.ts::getModelSettings and the model check > reads each part by the name the API sends
digest: 7fe5c8f31f25511e84d34a2fe200cf3248c44ea75dfc3f09e55ccf91bfd5ad9e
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/api/client.modelCheck.test.ts -t '^getModelSettings and the model check > reads each part by the name the API sends$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (956c28fc7 with 7.625.00's first and second parts applied, unstaged: S3, S4's hand-over 1 and voc-mp-d's -7621-2, -7625-4 and gaps parts A and B) at 956c28fc7da744168f48f4d877bf66b90526081d (tree 8e1f81c1), the gate's own pinned command. The author's tree was not edited.

## Break

The client reads the deployment default's fall from the legacy pick's field name, so it reports the wrong fall. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/api/client.ts
+++ b/voc-datalake/frontend/src/api/client.ts
@@ -453,1 +453,1 @@
-      deployment_default_fallback: readFallback(raw.deployment_default_fallback),
+      deployment_default_fallback: readFallback(raw.model_id_fallback),
```

## Red

```
 ❯ src/api/client.modelCheck.test.ts (3 tests | 1 failed | 2 skipped) 10ms
   ❯ getModelSettings and the model check (3)
     × reads each part by the name the API sends 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/api/client.modelCheck.test.ts > getModelSettings and the model check > reads each part by the name the API sends
AssertionError: expected [ { …(3) }, { …(3) }, true, …(2) ] to strictly equal [ { …(3) }, { …(2) }, true, …(2) ]
- Expected
+ Received
-     "to": null,
+     "to": "global.anthropic.claude-sonnet-5-5",
+     "why": "No access.",
 ❯ src/api/client.modelCheck.test.ts:36:95
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/api/client.modelCheck.test.ts > getModelSettings and the model check > reads each part by the name the API sends 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/api/client.modelCheck.test.ts > getModelSettings and the model check > reads each part by the name the API sends 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/api/client.modelCheck.test.ts > getModelSettings and the model check > reads each part by the name the API sends 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **tests_item**: the test pins one of 7.625.00 (S4: the AI models page and the pickers say the model check)'s rules, the one the break above breaks (the client reads the deployment default's fall from the legacy pick's field name, so it reports the wrong fall).
- **real_path**: it drives the product's own code (client.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 8e1f81c1 at 956c28fc7da744168f48f4d877bf66b90526081d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
