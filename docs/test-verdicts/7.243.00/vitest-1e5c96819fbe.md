---
item: 7.243.00
test: voc-datalake/lambda/stream/src/evals/account.test.ts::the account > answers each metric with its own window and key, and an empty store search with nothing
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/evals/account.test.ts -t '^the account > answers each metric with its own window and key, and an empty store search with nothing$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 3d986600e, the carry's base.

## Break

A dimension metric answers without its key.

```diff
diff --git a/voc-datalake/lambda/stream/src/evals/account.ts b/voc-datalake/lambda/stream/src/evals/account.ts
--- a/voc-datalake/lambda/stream/src/evals/account.ts
+++ b/voc-datalake/lambda/stream/src/evals/account.ts
@@ -52,7 +52,7 @@
   const body = EMPTY_METRICS[metric];
   if (body === undefined) return notFound();
   const window = metric === 'github' ? { window_days: daysOf(call) } : {};
-  const key = metric === 'dimensions' ? { key: String(call.query?.key ?? '') } : {};
+  const key = {};
   return { period_days: daysOf(call), is_partial: false, ...window, ...key, ...body };
 }
 
```

## Red

```
     × answers each metric with its own window and key, and an empty store search with nothing 9ms
 Test Files  1 failed (1)
      Tests  1 failed | 15 skipped (16)
 FAIL  src/evals/account.test.ts > the account > answers each metric with its own window and key, and an empty store search with nothing
AssertionError: expected [ { period_days: 7, …(4) }, …(2) ] to strictly equal [ { period_days: 7, …(4) }, …(2) ]
- Expected
+ Received
-     "key": "product",
 ❯ src/evals/account.test.ts:236:8
```

The failure is the test's own expectation, shown above.

## Green

After `account.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/evals/account.test.ts > the account > answers each metric with its own window and key, and an empty store search with nothing 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/evals/account.test.ts > the account > answers each metric with its own window and key, and an empty store search with nothing 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/evals/account.test.ts > the account > answers each metric with its own window and key, and an empty store search with nothing 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

## Reasons

- **Tests the item.** Answers each metric with its own window and key, and an empty store search with nothing.
- **Real path.** The real eval harness (`evals/account.ts`, `runner.ts`, `compare.ts`, `cli.ts`) and the real tool catalogue over the account's fake routes; the AWS clients spied on, nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a dimension metric answers without its key), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
