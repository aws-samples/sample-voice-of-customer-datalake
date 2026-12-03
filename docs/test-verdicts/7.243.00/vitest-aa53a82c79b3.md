---
item: 7.243.00
test: voc-datalake/lambda/stream/src/evals/account.test.ts::the harness-error guard > passes any other error of a run on as it is (a bug keeps its type and stack)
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/evals/account.test.ts -t '^the harness-error guard > passes any other error of a run on as it is \(a bug keeps its type and stack\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 3d986600e, the carry's base.

## Break

Any error of a run is wrapped as a harness error (a bug loses its type).

```diff
diff --git a/voc-datalake/lambda/stream/src/evals/compare.ts b/voc-datalake/lambda/stream/src/evals/compare.ts
--- a/voc-datalake/lambda/stream/src/evals/compare.ts
+++ b/voc-datalake/lambda/stream/src/evals/compare.ts
@@ -82,7 +82,6 @@
         .catch((error: unknown) => {
           // A run that cannot be scored (a harness error) stops the comparison: say where, and what was spent before it.
           // Anything else is a bug and goes on as it is (its type and stack).
-          if (!(error instanceof EvalError)) throw error;
           throw new EvalError(`${evalCase.id}@${model}: ${error.message} (the comparison spent ${spend.usd.toFixed(4)} USD on `
             + `${String(results.length)} scored run(s) before it)`, { cause: error });
         });
```

## Red

```
     × passes any other error of a run on as it is (a bug keeps its type and stack) 12ms
 Test Files  1 failed (1)
      Tests  1 failed | 15 skipped (16)
 FAIL  src/evals/account.test.ts > the harness-error guard > passes any other error of a run on as it is (a bug keeps its type and stack)
AssertionError: expected EvalError: account@global.anthropic.claud… to be TypeError: x is not a function // Object.is equality
- Expected
+ Received
- TypeError {
-   "message": "x is not a function",
+ EvalError {
+   "message": "account@global.anthropic.claude-haiku-5-5: x is not a function (the comparison spent 0.0000 USD on 0 scored run(s) before it)",
+   "name": "EvalError",
 ❯ src/evals/account.test.ts:323:154
```

The failure is the test's own expectation, shown above.

## Green

After `compare.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/evals/account.test.ts > the harness-error guard > passes any other error of a run on as it is (a bug keeps its type and stack) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/evals/account.test.ts > the harness-error guard > passes any other error of a run on as it is (a bug keeps its type and stack) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/evals/account.test.ts > the harness-error guard > passes any other error of a run on as it is (a bug keeps its type and stack) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

## Reasons

- **Tests the item.** Passes any other error of a run on as it is (a bug keeps its type and stack).
- **Real path.** The real eval harness (`evals/account.ts`, `runner.ts`, `compare.ts`, `cli.ts`) and the real tool catalogue over the account's fake routes; the AWS clients spied on, nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (any error of a run is wrapped as a harness error (a bug loses its type)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
