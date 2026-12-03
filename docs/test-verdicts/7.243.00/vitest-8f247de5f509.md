---
item: 7.243.00
test: voc-datalake/lambda/stream/src/evals/account.test.ts::the harness-error guard > stops the case as a harness error, with no more model calls, and the same case runs cleanly on the account
digest: 971722d7260122987579de5d81ed7a898b0ed688451c6b3179ff74569faf2495
verdict: ACCEPT
evaluator: voc-eval/158
author: voc-mp-c/author
sha: 3d986600e
tree: cc513ce5cfb93fe7455719f43b622c70db514af7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A real-model run of the assistant eval harness reaches no backend but the model: every route a tool can reach is answered by an account (a quiet deployment, a case's reviews its feedback, a store that finds the app asked for) under each case's own routes; a route neither fakes, or a tool's own model call, stops the case as a harness error with no more model calls, never scored; a comparison names case@model and the spend; a run sends the browser's 14-day window; --json prints only the JSON on stdout.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/evals/account.test.ts -t '^the harness-error guard > stops the case as a harness error, with no more model calls, and the same case runs cleanly on the account$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 3d986600e, the carry's base.

## Break

After a harness error the run makes more model calls.

```diff
diff --git a/voc-datalake/lambda/stream/src/evals/runner.ts b/voc-datalake/lambda/stream/src/evals/runner.ts
--- a/voc-datalake/lambda/stream/src/evals/runner.ts
+++ b/voc-datalake/lambda/stream/src/evals/runner.ts
@@ -203,7 +203,6 @@
   budgetUsd: number, harnessErrors: readonly string[]) {
   return async function* (params: ConverseStreamParams): AsyncGenerator<ConverseStreamOutput> {
     // Once a tool reached something unfaked the run is the harness's failure: no more paid model calls on it.
-    if (harnessErrors.length > 0) throw new EvalError(HARNESS_STOPPED);
     if (costOf(usage) >= budgetUsd) throw new EvalError(BUDGET_SPENT);
     for await (const event of converse(params)) {
       const spent = event.metadata?.usage;
```

## Red

```
     × stops the case as a harness error, with no more model calls, and the same case runs cleanly on the account 71ms
 Test Files  1 failed (1)
      Tests  1 failed | 15 skipped (16)
 FAIL  src/evals/account.test.ts > the harness-error guard > stops the case as a harness error, with no more model calls, and the same case runs cleanly on the account
AssertionError: expected 2 to be 1 // Object.is equality
- Expected
+ Received
- 1
+ 2
 ❯ src/evals/account.test.ts:306:25
```

The failure is the test's own expectation, shown above.

## Green

After `runner.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/evals/account.test.ts > the harness-error guard > stops the case as a harness error, with no more model calls, and the same case runs cleanly on the account 161ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/evals/account.test.ts > the harness-error guard > stops the case as a harness error, with no more model calls, and the same case runs cleanly on the account 30ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/evals/account.test.ts > the harness-error guard > stops the case as a harness error, with no more model calls, and the same case runs cleanly on the account 58ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

## Reasons

- **Tests the item.** Stops the case as a harness error, with no more model calls, and the same case runs cleanly on the account.
- **Real path.** The real eval harness (`evals/account.ts`, `runner.ts`, `compare.ts`, `cli.ts`) and the real tool catalogue over the account's fake routes; the AWS clients spied on, nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (after a harness error the run makes more model calls), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
