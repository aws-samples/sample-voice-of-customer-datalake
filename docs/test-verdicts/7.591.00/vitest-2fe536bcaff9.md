---
item: 7.591.00
test: voc-datalake/frontend/src/components/SourcesManager/erasureEngineeringRuns.test.tsx::an erasure's engineering runs held back by a child run still under way > reads the count and the holding runs from the job row
digest: b05147c5b5f79801e994223dd1a33749905fb415188901d8c49778fafd928f6a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Part A's follow-up (the engineering bucket's erasure, 7.582.00's landing review; voc-lead's 12:03; TENETS.md D5): the two should-fixes its CHANGELOG named, voc-eval's test points and the validate fin…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/erasureEngineeringRuns.test.tsx -t '^an erasure'"'"'s engineering runs held back by a child run still under way > reads the count and the holding runs from the job row$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

The job schema no longer reads engineering_runs_holding, so zod's z.object drops the field. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/api/sourceProfilesApi.ts
+++ b/voc-datalake/frontend/src/api/sourceProfilesApi.ts
@@ -1,1 +1,1 @@
-  engineering_runs_holding: KeptKeysSchema,
+  // engineering_runs_holding: KeptKeysSchema, // voc-eval2 break
```

## Red

```
   → expected [ 1, undefined ] to strictly equal [ 1, [ '01JE00000000000000000000C0' ] ]
 FAIL  src/components/SourcesManager/erasureEngineeringRuns.test.tsx > an erasure's engineering runs held back by a child run still under way > reads the count and the holding runs from the job row
AssertionError: expected [ 1, undefined ] to strictly equal [ 1, [ '01JE00000000000000000000C0' ] ]
- Expected
+ Received
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ src/components/SourcesManager/erasureEngineeringRuns.test.tsx > an erasure's engineering runs held back by a child run still under way > reads the count and the holding runs from the job row 4ms
Test Files  1 passed (1)
Tests  1 passed | 9 skipped (10)
```

```
✓ src/components/SourcesManager/erasureEngineeringRuns.test.tsx > an erasure's engineering runs held back by a child run still under way > reads the count and the holding runs from the job row 4ms
Test Files  1 passed (1)
Tests  1 passed | 9 skipped (10)
```

```
✓ src/components/SourcesManager/erasureEngineeringRuns.test.tsx > an erasure's engineering runs held back by a child run still under way > reads the count and the holding runs from the job row 4ms
Test Files  1 passed (1)
Tests  1 passed | 9 skipped (10)
```

## Reasons

- **tests_item**: the test pins one of part A's follow-up's rules, the one the break above breaks (the job schema no longer reads engineering_runs_holding, so zod's z.object drops the field.).
- **real_path**: it drives the product's own code (sourceProfilesApi.ts) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The first toStrictEqual([1, ['01JE00000000000000000000C0']]) fails because held?.engineering_runs_holding?.keys is undefined.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
