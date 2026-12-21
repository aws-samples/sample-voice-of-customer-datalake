---
item: 7.625.00
test: voc-datalake/frontend/src/pages/Settings/AiModelSection.modelCheck.test.tsx::surfaceNotes > says Automatic's pin fell, and what the row runs, only on Automatic
digest: 30607d3158a5e5875f17ed4bfe493a00e23408797145462e97252c74c0339896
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Settings/AiModelSection.modelCheck.test.tsx -t '^surfaceNotes > says Automatic'"'"'s pin fell, and what the row runs, only on Automatic$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (956c28fc7 with 7.625.00's first and second parts applied, unstaged: S3, S4's hand-over 1 and voc-mp-d's -7621-2, -7625-4 and gaps parts A and B) at 956c28fc7da744168f48f4d877bf66b90526081d (tree 8e1f81c1), the gate's own pinned command. The author's tree was not edited.

## Break

Automatic's pin fall names the pin's own fallback instead of what the row actually runs. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Settings/surfaceNotes.ts
+++ b/voc-datalake/frontend/src/pages/Settings/surfaceNotes.ts
@@ -53,1 +53,1 @@
-  return [{ key: 'fallsTo', values: { from: labelOf(automaticFall.from), to: labelOf(input.resolvedId) } },
+  return [{ key: 'fallsTo', values: { from: labelOf(automaticFall.from), to: labelOf(automaticFall.to ?? input.resolvedId) } },
```

## Red

```
 ❯ src/pages/Settings/AiModelSection.modelCheck.test.tsx (32 tests | 1 failed | 31 skipped) 8ms
   ❯ surfaceNotes (6)
     × says Automatic's pin fell, and what the row runs, only on Automatic 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 31 skipped (32)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/pages/Settings/AiModelSection.modelCheck.test.tsx > surfaceNotes > says Automatic's pin fell, and what the row runs, only on Automatic
AssertionError: expected [ …(2) ] to strictly equal [ …(2) ]
- Expected
+ Received
-         "to": "global.anthropic.claude-sonnet-5-5",
+         "to": "global.anthropic.claude-sonnet-5",
 ❯ src/pages/Settings/AiModelSection.modelCheck.test.tsx:332:89
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/pages/Settings/AiModelSection.modelCheck.test.tsx > surfaceNotes > says Automatic's pin fell, and what the row runs, only on Automatic 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 31 skipped (32)
```

```
 ✓ src/pages/Settings/AiModelSection.modelCheck.test.tsx > surfaceNotes > says Automatic's pin fell, and what the row runs, only on Automatic 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 31 skipped (32)
```

```
 ✓ src/pages/Settings/AiModelSection.modelCheck.test.tsx > surfaceNotes > says Automatic's pin fell, and what the row runs, only on Automatic 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 31 skipped (32)
```

## Reasons

- **tests_item**: the test pins one of 7.625.00 (S4: the AI models page and the pickers say the model check)'s rules, the one the break above breaks (automatic's pin fall names the pin's own fallback instead of what the row actually runs).
- **real_path**: it drives the product's own code (surfaceNotes.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
