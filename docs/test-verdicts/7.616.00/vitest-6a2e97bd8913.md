---
item: 7.616.00
test: voc-datalake/frontend/src/api/engineeringJudgementApi.test.ts::engineeringJudgementApi > reads a seat's line leniently: a wrong field never applies, nor names a model or a reason
digest: 1f9ab588e55e30a1a653dc8ef48477d77dfe2cbe0541d9018fee93979240a1b2
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A deployment administrator can run the six judgement seats on Fable 5.2, off by default and only where the account's retention allows it; native Fable's follow-ups: the run and start dialogs grey Fab…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/api/engineeringJudgementApi.test.ts -t '^engineeringJudgementApi > reads a seat'"'"'s line leniently: a wrong field never applies, nor names a model or a reason$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (e25cf6149 with 7.616.00 applied, unstaged) at e25cf614918ad899bc071cee3ad20432c762d71a (tree c3c8540f), the gate's own pinned command. The author's tree was not edited.

## Break

A wrong seat field is read as applies. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/api/engineeringJudgementApi.ts
+++ b/voc-datalake/frontend/src/api/engineeringJudgementApi.ts
@@ -16,1 +16,1 @@
-const SeatSchema = z.object({ applies: z.boolean().catch(false), model: maybeText, reason: maybeText })
+const SeatSchema = z.object({ applies: z.boolean().catch(true), model: maybeText, reason: maybeText })
```

## Red

```
 ❯ src/api/engineeringJudgementApi.test.ts (6 tests | 1 failed | 5 skipped) 9ms
   ❯ engineeringJudgementApi (6)
     × reads a seat's line leniently: a wrong field never applies, nor names a model or a reason 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/api/engineeringJudgementApi.test.ts > engineeringJudgementApi > reads a seat's line leniently: a wrong field never applies, nor names a model or a reason
AssertionError: expected { on: true, by: 'alice', …(2) } to match object { seats: { hunter: { …(3) } } }
- Expected
+ Received
-       "applies": false,
+       "applies": true,
 ❯ src/api/engineeringJudgementApi.test.ts:38:50
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/api/engineeringJudgementApi.test.ts > engineeringJudgementApi > reads a seat's line leniently: a wrong field never applies, nor names a model or a reason 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/api/engineeringJudgementApi.test.ts > engineeringJudgementApi > reads a seat's line leniently: a wrong field never applies, nor names a model or a reason 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/api/engineeringJudgementApi.test.ts > engineeringJudgementApi > reads a seat's line leniently: a wrong field never applies, nor names a model or a reason 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **tests_item**: the test pins one of 7.616.00 (Fable for the judgement seats; a workspace's every counter swept at its delete)'s rules, the one the break above breaks (a wrong seat field is read as applies).
- **real_path**: it drives the product's own code (engineeringJudgementApi.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion or expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
