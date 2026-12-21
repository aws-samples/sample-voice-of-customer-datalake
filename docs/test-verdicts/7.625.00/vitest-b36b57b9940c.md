---
item: 7.625.00
test: voc-datalake/frontend/src/pages/Settings/AiModelSection.modelCheck.test.tsx::the model check's state > stops re-reading one claim after it first saw the check under way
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Settings/AiModelSection.modelCheck.test.tsx -t '^the model check'"'"'s state > stops re-reading one claim after it first saw the check under way$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (956c28fc7 with 7.625.00's first and second parts applied, unstaged: S3, S4's hand-over 1 and voc-mp-d's -7621-2, -7625-4 and gaps parts A and B) at 956c28fc7da744168f48f4d877bf66b90526081d (tree 8e1f81c1), the gate's own pinned command. The author's tree was not edited.

## Break

The page restarts its claim clock on every read, so it never stops re-reading a check that stays under way. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Settings/AiModelSection.tsx
+++ b/voc-datalake/frontend/src/pages/Settings/AiModelSection.tsx
@@ -91,1 +91,1 @@
-      underWaySince.current = check?.under_way === true ? (underWaySince.current ?? Date.now()) : null
+      underWaySince.current = check?.under_way === true ? Date.now() : null
```

## Red

```
 ❯ src/pages/Settings/AiModelSection.modelCheck.test.tsx (32 tests | 1 failed | 31 skipped) 69ms
   ❯ the model check's state (16)
     × stops re-reading one claim after it first saw the check under way 67ms
 Test Files  1 failed (1)
      Tests  1 failed | 31 skipped (32)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/pages/Settings/AiModelSection.modelCheck.test.tsx > the model check's state > stops re-reading one claim after it first saw the check under way
AssertionError: expected [ [], [], [], [], [], [], [], …(88) ] to have a length of 92 but got 95
- Expected
+ Received
- 92
+ 95
 ❯ src/pages/Settings/AiModelSection.modelCheck.test.tsx:161:52
    161|       expect(modelApi.getModelSettings.mock.calls).toHaveLength(reads)
 ❯ onACheckUnderWay src/pages/Settings/AiModelSection.modelCheck.test.tsx:77:5
 ❯ src/pages/Settings/AiModelSection.modelCheck.test.tsx:157:5
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/pages/Settings/AiModelSection.modelCheck.test.tsx > the model check's state > stops re-reading one claim after it first saw the check under way 65ms
 Test Files  1 passed (1)
      Tests  1 passed | 31 skipped (32)
```

```
 ✓ src/pages/Settings/AiModelSection.modelCheck.test.tsx > the model check's state > stops re-reading one claim after it first saw the check under way 65ms
 Test Files  1 passed (1)
      Tests  1 passed | 31 skipped (32)
```

```
 ✓ src/pages/Settings/AiModelSection.modelCheck.test.tsx > the model check's state > stops re-reading one claim after it first saw the check under way 62ms
 Test Files  1 passed (1)
      Tests  1 passed | 31 skipped (32)
```

## Reasons

- **tests_item**: the test pins one of 7.625.00 (S4: the AI models page and the pickers say the model check)'s rules, the one the break above breaks (the page restarts its claim clock on every read, so it never stops re-reading a check that stays under way).
- **real_path**: it drives the product's own code (AiModelSection.tsx) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
