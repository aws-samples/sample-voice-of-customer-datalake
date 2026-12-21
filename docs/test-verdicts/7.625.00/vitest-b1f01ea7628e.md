---
item: 7.625.00
test: voc-datalake/frontend/src/pages/Settings/AiModelSection.test.tsx::AiModelSection > lists the model tuned for the surface under "Recommended" on a pinned deployment, not the pin
digest: d0e90dd9a8d3f6d8578b135ca2eeee8dc9109f402d831f409070bf7906c921fb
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Settings/AiModelSection.test.tsx -t '^AiModelSection > lists the model tuned for the surface under "Recommended" on a pinned deployment, not the pin$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (956c28fc7 with all of 7.625.00's parts applied, unstaged: S3, S4, S4e and voc-mp-d's -7621-2, -7625-4 and gaps parts A and B) at 956c28fc7da744168f48f4d877bf66b90526081d (tree 8e1f81c1), the gate's own pinned command. The author's tree was not edited.

## Break

"Recommended" lists what Automatic runs (the API's default_id, a pin on a pinned deployment), not the model tuned for the surface. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Settings/AiModelSection.tsx
+++ b/voc-datalake/frontend/src/pages/Settings/AiModelSection.tsx
@@ -226,1 +226,1 @@
-              recommendedId={surfaceCheck.built_in_default ?? ''}
+              recommendedId={surface.default_id ?? ''}
```

## Red

```
 ❯ src/pages/Settings/AiModelSection.test.tsx (20 tests | 1 failed | 19 skipped) 164ms
   ❯ AiModelSection (20)
     × lists the model tuned for the surface under "Recommended" on a pinned deployment, not the pin 161ms
 Test Files  1 failed (1)
      Tests  1 failed | 19 skipped (20)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/pages/Settings/AiModelSection.test.tsx > AiModelSection > lists the model tuned for the surface under "Recommended" on a pinned deployment, not the pin
AssertionError: expected [ …(2) ] to strictly equal [ …(2) ]
- Expected
+ Received
-     "Claude Opus 5",
+     "Claude Sonnet 4.6",
 ❯ src/pages/Settings/AiModelSection.test.tsx:137:106
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/pages/Settings/AiModelSection.test.tsx > AiModelSection > lists the model tuned for the surface under "Recommended" on a pinned deployment, not the pin 152ms
 Test Files  1 passed (1)
      Tests  1 passed | 19 skipped (20)
```

```
 ✓ src/pages/Settings/AiModelSection.test.tsx > AiModelSection > lists the model tuned for the surface under "Recommended" on a pinned deployment, not the pin 153ms
 Test Files  1 passed (1)
      Tests  1 passed | 19 skipped (20)
```

```
 ✓ src/pages/Settings/AiModelSection.test.tsx > AiModelSection > lists the model tuned for the surface under "Recommended" on a pinned deployment, not the pin 184ms
 Test Files  1 passed (1)
      Tests  1 passed | 19 skipped (20)
```

## Reasons

- **tests_item**: the test pins one of 7.625.00 (S4e: the AI models page's Recommended is the model tuned for the surface)'s rules, the one the break above breaks ("Recommended" lists what Automatic runs (the API's default_id, a pin on a pinned deployment), not the model tuned for the surface).
- **real_path**: it drives the product's own code (AiModelSection.tsx) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
