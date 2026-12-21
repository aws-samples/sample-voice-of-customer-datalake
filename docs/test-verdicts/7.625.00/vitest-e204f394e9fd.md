---
item: 7.625.00
test: voc-datalake/frontend/src/pages/Settings/AiModelSection.test.tsx::AiModelSection > labels Automatic by what the API says the surface runs, not by the pin it names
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Settings/AiModelSection.test.tsx -t '^AiModelSection > labels Automatic by what the API says the surface runs, not by the pin it names$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (956c28fc7 with 7.625.00's first and second parts applied, unstaged: S3, S4's hand-over 1 and voc-mp-d's -7621-2, -7625-4 and gaps parts A and B) at 956c28fc7da744168f48f4d877bf66b90526081d (tree 8e1f81c1), the gate's own pinned command. The author's tree was not edited.

## Break

Automatic is labelled by the global pin the answer names instead of the default_id the surface actually runs. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Settings/AiModelSection.tsx
+++ b/voc-datalake/frontend/src/pages/Settings/AiModelSection.tsx
@@ -203,1 +203,1 @@
-          const automaticId = surface.default_id
+          const automaticId = (pinIsGlobal ? data.model_id : null) ?? surface.default_id
```

## Red

```
 ❯ src/pages/Settings/AiModelSection.test.tsx (20 tests | 1 failed | 19 skipped) 167ms
   ❯ AiModelSection (20)
     × labels Automatic by what the API says the surface runs, not by the pin it names 165ms
 Test Files  1 failed (1)
      Tests  1 failed | 19 skipped (20)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/pages/Settings/AiModelSection.test.tsx > AiModelSection > labels Automatic by what the API says the surface runs, not by the pin it names
AssertionError: expected 'Automatic — Claude Opus 5' to be 'Automatic — Claude Sonnet 5.5' // Object.is equality
Expected: "Automatic — Claude Sonnet 5.5"
Received: "Automatic — Claude Opus 5"
 ❯ src/pages/Settings/AiModelSection.test.tsx:244:47
    244|     expect(automaticOptionOf('AI Assistant')).toBe('Automatic — Claude…
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/pages/Settings/AiModelSection.test.tsx > AiModelSection > labels Automatic by what the API says the surface runs, not by the pin it names 160ms
 Test Files  1 passed (1)
      Tests  1 passed | 19 skipped (20)
```

```
 ✓ src/pages/Settings/AiModelSection.test.tsx > AiModelSection > labels Automatic by what the API says the surface runs, not by the pin it names 141ms
 Test Files  1 passed (1)
      Tests  1 passed | 19 skipped (20)
```

```
 ✓ src/pages/Settings/AiModelSection.test.tsx > AiModelSection > labels Automatic by what the API says the surface runs, not by the pin it names 147ms
 Test Files  1 passed (1)
      Tests  1 passed | 19 skipped (20)
```

## Reasons

- **tests_item**: the test pins one of 7.625.00 (S4: the AI models page and the pickers say the model check)'s rules, the one the break above breaks (automatic is labelled by the global pin the answer names instead of the default_id the surface actually runs).
- **real_path**: it drives the product's own code (AiModelSection.tsx) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 8e1f81c1 at 956c28fc7da744168f48f4d877bf66b90526081d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
