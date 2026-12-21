---
item: 7.624.00
test: voc-datalake/lambda/stream/src/handler.test.ts::handler > reads the model check's verdicts through its one client and table, and is refused when none passes
digest: deff411af74a493e2a1d1a3b6296f535d430a7a0843b7bca880f4765b262c0b6
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: d66fc1a34e114f0db112ab4bc4d27409d4fd64fd
tree: 25887c961b6240a9060217009c6c052f3427e417
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Two importer data-loss fixes: the web reviews ingestor keeps a later page's reviews when a page fails, and no ingestor's watermark moves before the reviews it covers are sent.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/handler.test.ts -t '^handler > reads the model check'"'"'s verdicts through its one client and table, and is refused when none passes$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (d66fc1a34 with S2b and voc-mp-d's parts 1-3 applied, unstaged; the ingestor's handler.py merged, 2d53db92) at d66fc1a34e114f0db112ab4bc4d27409d4fd64fd (tree 25887c96), the gate's own pinned command. The author's tree was not edited.

## Break

The handler never reads the model check's verdicts, so a run with no passing model is not refused. In the scratch tree:

```diff
--- a/voc-datalake/lambda/stream/src/handler.ts
+++ b/voc-datalake/lambda/stream/src/handler.ts
@@ -67,1 +67,1 @@
-  checkVerdicts: () => checkVerdicts(docClient, AGGREGATES_TABLE),
+  checkVerdicts: () => Promise.resolve(undefined),
```

## Red

```
 ❯ src/handler.test.ts (19 tests | 1 failed | 18 skipped) 21ms
   ❯ handler (7)
     × reads the model check's verdicts through its one client and table, and is refused when none passes 20ms
 Test Files  1 failed (1)
      Tests  1 failed | 18 skipped (19)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/handler.test.ts > handler > reads the model check's verdicts through its one client and table, and is refused when none passes
AssertionError: expected "vi.fn()" to be called with arguments: [ { send: [Function Mock] }, '' ]
 ❯ src/handler.test.ts:146:31
    146|     expect(mockCheckVerdicts).toHaveBeenCalledWith(fakeDocClient, '');
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/handler.test.ts > handler > reads the model check's verdicts through its one client and table, and is refused when none passes 19ms
 Test Files  1 passed (1)
      Tests  1 passed | 18 skipped (19)
```

```
 ✓ src/handler.test.ts > handler > reads the model check's verdicts through its one client and table, and is refused when none passes 18ms
 Test Files  1 passed (1)
      Tests  1 passed | 18 skipped (19)
```

```
 ✓ src/handler.test.ts > handler > reads the model check's verdicts through its one client and table, and is refused when none passes 18ms
 Test Files  1 passed (1)
      Tests  1 passed | 18 skipped (19)
```

## Reasons

- **tests_item**: the test pins one of 7.624.00 (S2b: the chat and the assistant's runs read the model check)'s rules, the one the break above breaks (the handler never reads the model check's verdicts, so a run with no passing model is not refused).
- **real_path**: it drives the product's own code (handler.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
