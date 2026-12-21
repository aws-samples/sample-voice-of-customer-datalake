---
item: 7.625.00
test: voc-datalake/frontend/src/pages/Agents/Registry/RoleModelSetting.test.tsx::Registry: a role's model > says the server's refusal at the field: the select is described by it and marked invalid
digest: 03802dec271cb25ea6f8a994034b8ccfa7fc70842d2757d4e3dbe9c247336511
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/Registry/RoleModelSetting.test.tsx -t '^Registry: a role'"'"'s model > says the server'"'"'s refusal at the field: the select is described by it and marked invalid$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (956c28fc7 with 7.625.00's first parts applied, unstaged: S3's hand-over 2 and voc-mp-d's -7621-2 and -7625-4) at 956c28fc7da744168f48f4d877bf66b90526081d (tree 8e1f81c1), the gate's own pinned command. The author's tree was not edited.

## Break

A model select the server refused is said to be refused but is no longer marked invalid. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Agents/ModelChoiceField.tsx
+++ b/voc-datalake/frontend/src/pages/Agents/ModelChoiceField.tsx
@@ -168,1 +168,1 @@
-  return { 'aria-invalid': refusal.check || refusal.error ? true : undefined,
+  return { 'aria-invalid': refusal.check ? true : undefined,
```

## Red

```
 ❯ src/pages/Agents/Registry/RoleModelSetting.test.tsx (27 tests | 1 failed | 26 skipped) 175ms
   ❯ Registry: a role's model (27)
     × says the server's refusal at the field: the select is described by it and marked invalid 173ms
 Test Files  1 failed (1)
      Tests  1 failed | 26 skipped (27)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/pages/Agents/Registry/RoleModelSetting.test.tsx > Registry: a role's model > says the server's refusal at the field: the select is described by it and marked invalid
AssertionError: expected [ …(3) ] to strictly equal [ …(3) ]
- Expected
+ Received
-   "true",
+   null,
 ❯ src/pages/Agents/Registry/RoleModelSetting.test.tsx:260:8
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/pages/Agents/Registry/RoleModelSetting.test.tsx > Registry: a role's model > says the server's refusal at the field: the select is described by it and marked invalid 172ms
 Test Files  1 passed (1)
      Tests  1 passed | 26 skipped (27)
```

```
 ✓ src/pages/Agents/Registry/RoleModelSetting.test.tsx > Registry: a role's model > says the server's refusal at the field: the select is described by it and marked invalid 153ms
 Test Files  1 passed (1)
      Tests  1 passed | 26 skipped (27)
```

```
 ✓ src/pages/Agents/Registry/RoleModelSetting.test.tsx > Registry: a role's model > says the server's refusal at the field: the select is described by it and marked invalid 148ms
 Test Files  1 passed (1)
      Tests  1 passed | 26 skipped (27)
```

## Reasons

- **tests_item**: the test pins one of 7.625.00 (S3: the engineering runs and the plan step read the model check)'s rules, the one the break above breaks (a model select the server refused is said to be refused but is no longer marked invalid).
- **real_path**: it drives the product's own code (ModelChoiceField.tsx) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
