---
item: 7.607.00
test: voc-datalake/frontend/src/pages/Agents/RunNowConfirm.test.tsx::RunNowConfirm: the model for this run (7.58.00) > offers neither Fable nor GPT 5.6 where the roles run on both harnesses (7.607.00)
digest: b022e5257485f5b5c839e17f9aca780e5a0a994d4e38f924d847acc1d6667d2c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: f2bcc5d58
tree: a3204a8a3c9d94e093da64173607d95932edfc45
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering model plan (the owner's item of 2026-12-14; train 61, voc-lead's 13:51 and 14:11).

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/RunNowConfirm.test.tsx -t '^RunNowConfirm: the model for this run \(7\.58\.00\) > offers neither Fable nor GPT 5\.6 where the roles run on both harnesses \(7\.607\.00\)$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

A run on both harnesses refuses only Fable, so the GPT 5.6 choices (Kiro only, refused on the native roles) are still offered. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Agents/modelChoice.ts
+++ b/voc-datalake/frontend/src/pages/Agents/modelChoice.ts
@@ -123,1 +123,1 @@
-const MIXED_REFUSED: ReadonlySet<NamedModelChoice> = new Set([...NATIVE_ONLY, ...KIRO_ONLY].filter((name) => name !== 'auto'))
+const MIXED_REFUSED: ReadonlySet<NamedModelChoice> = new Set([...NATIVE_ONLY])  // voc-eval2 break
```

## Red

```
 ❯ src/pages/Agents/RunNowConfirm.test.tsx (14 tests | 1 failed | 13 skipped) 162ms
   ❯ RunNowConfirm: the model for this run (7.58.00) (12)
     × offers neither Fable nor GPT 5.6 where the roles run on both harnesses (7.607.00) 161ms
 Test Files  1 failed (1)
      Tests  1 failed | 13 skipped (14)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > offers neither Fable nor GPT 5.6 where the roles run on both harnesses (7.607.00)
AssertionError: expected [ 'GPT 5.6 Sol (Kiro only)', …(2) ] to strictly equal []
- Expected
+ Received
- []
+ [
+   "GPT 5.6 Sol (Kiro only)",
+   "GPT 5.6 Terra (Kiro only)",
+   "GPT 5.6 Luna (Kiro only)",
+ ]
 ❯ src/pages/Agents/RunNowConfirm.test.tsx:105:74
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > offers neither Fable nor GPT 5.6 where the roles run on both harnesses (7.607.00) 157ms
 Test Files  1 passed (1)
      Tests  1 passed | 13 skipped (14)
```

```
 ✓ src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > offers neither Fable nor GPT 5.6 where the roles run on both harnesses (7.607.00) 153ms
 Test Files  1 passed (1)
      Tests  1 passed | 13 skipped (14)
```

```
 ✓ src/pages/Agents/RunNowConfirm.test.tsx > RunNowConfirm: the model for this run (7.58.00) > offers neither Fable nor GPT 5.6 where the roles run on both harnesses (7.607.00) 152ms
 Test Files  1 passed (1)
      Tests  1 passed | 13 skipped (14)
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan)'s rules, the one the break above breaks (a run on both harnesses refuses only Fable, so the GPT 5.6 choices (Kiro only, refused on the native roles) are still offered).
- **real_path**: it drives the product's own code (modelChoice.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: expect((await options()).filter((text) => text.includes('GPT 5.6'))).toStrictEqual([])
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
