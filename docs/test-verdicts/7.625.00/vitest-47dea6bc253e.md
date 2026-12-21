---
item: 7.625.00
test: voc-datalake/frontend/src/pages/Settings/AiModelSection.modelCheck.test.tsx::a row under the model check > keeps a saved pick that stopped passing as its option, said so, with what the surface runs instead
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Settings/AiModelSection.modelCheck.test.tsx -t '^a row under the model check > keeps a saved pick that stopped passing as its option, said so, with what the surface runs instead$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (956c28fc7 with 7.625.00's first and second parts applied, unstaged: S3, S4's hand-over 1 and voc-mp-d's -7621-2, -7625-4 and gaps parts A and B) at 956c28fc7da744168f48f4d877bf66b90526081d (tree 8e1f81c1), the gate's own pinned command. The author's tree was not edited.

## Break

A saved pick the check now fails is no longer kept as its select's option unless it is an unsaved draft. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Settings/AiModelSection.tsx
+++ b/voc-datalake/frontend/src/pages/Settings/AiModelSection.tsx
@@ -224,1 +224,1 @@
-              unavailablePick={unavailableById.get(draft) ?? unavailableById.get(stored)}
+              unavailablePick={drafts[surface.key] !== undefined ? unavailableById.get(draft) : undefined}
```

## Red

```
 ❯ src/pages/Settings/AiModelSection.modelCheck.test.tsx (32 tests | 1 failed | 31 skipped) 5076ms
   ❯ a row under the model check (10)
     × keeps a saved pick that stopped passing as its option, said so, with what the surface runs instead 5074ms
 Test Files  1 failed (1)
      Tests  1 failed | 31 skipped (32)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/pages/Settings/AiModelSection.modelCheck.test.tsx > a row under the model check > keeps a saved pick that stopped passing as its option, said so, with what the surface runs instead
Error: expect(element).toHaveValue(global.anthropic.claude-opus-5-5)
Expected the element to have value:
Received:
 ❯ src/pages/Settings/AiModelSection.modelCheck.test.tsx:204:42
    204|     await waitFor(() => { expect(select).toHaveValue(OPUS55) })
 ❯ runWithExpensiveErrorDiagnosticsDisabled node_modules/@testing-library/dom/dist/config.js:47:12
 ❯ checkCallback node_modules/@testing-library/dom/dist/wait-for.js:124:77
 ❯ Timeout.checkRealTimersCallback node_modules/@testing-library/dom/dist/wait-for.js:118:16
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/pages/Settings/AiModelSection.modelCheck.test.tsx > a row under the model check > keeps a saved pick that stopped passing as its option, said so, with what the surface runs instead 120ms
 Test Files  1 passed (1)
      Tests  1 passed | 31 skipped (32)
```

```
 ✓ src/pages/Settings/AiModelSection.modelCheck.test.tsx > a row under the model check > keeps a saved pick that stopped passing as its option, said so, with what the surface runs instead 120ms
 Test Files  1 passed (1)
      Tests  1 passed | 31 skipped (32)
```

```
 ✓ src/pages/Settings/AiModelSection.modelCheck.test.tsx > a row under the model check > keeps a saved pick that stopped passing as its option, said so, with what the surface runs instead 132ms
 Test Files  1 passed (1)
      Tests  1 passed | 31 skipped (32)
```

## Reasons

- **tests_item**: the test pins one of 7.625.00 (S4: the AI models page and the pickers say the model check)'s rules, the one the break above breaks (a saved pick the check now fails is no longer kept as its select's option unless it is an unsaved draft).
- **real_path**: it drives the product's own code (AiModelSection.tsx) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
