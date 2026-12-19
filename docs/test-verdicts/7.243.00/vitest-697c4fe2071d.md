---
item: 7.243.00
test: voc-datalake/lambda/stream/src/evals/account.test.ts::the account > matches a route by segment: `:name` one, a last `**` one or more, nothing else
digest: 42716053eecab2f61d37e960266ef00d3cd63ae817f127a2677cf74378956c77
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: e25cf6149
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

A real-model run of the assistant eval harness reaches no backend but the model: every route a tool can reach is answered by an account (a quiet deployment, a case's reviews its feedback, a store that finds the app asked for) under each case's own routes; a route neither fakes, or a tool's own model call, stops the case as a harness error with no more model calls, never scored; a comparison names case@model and the spend; a run sends the browser's 14-day window; --json prints only the JSON on stdout.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/evals/account.test.ts -t '^the account > matches a route by segment: `:name` one, a last `\*\*` one or more, nothing else$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 3d986600e, the carry's base.

## Break

A last `**` matches zero segments too.

```diff
diff --git a/voc-datalake/lambda/stream/src/evals/account.ts b/voc-datalake/lambda/stream/src/evals/account.ts
--- a/voc-datalake/lambda/stream/src/evals/account.ts
+++ b/voc-datalake/lambda/stream/src/evals/account.ts
@@ -226,7 +226,7 @@
   const got = key.split('/');
   const rest = want.at(-1) === '**';
   const fixed = rest ? want.slice(0, -1) : want;
-  const sized = rest ? got.length > fixed.length : got.length === fixed.length;
+  const sized = rest ? got.length >= fixed.length : got.length === fixed.length;
   return sized && fixed.every((part, i) => part === got[i] || (part.startsWith(':') && (got[i] ?? '') !== ''));
 }
```

## Red

```
     × matches a route by segment: `:name` one, a last `**` one or more, nothing else 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 15 skipped (16)
 FAIL  src/evals/account.test.ts > the account > matches a route by segment: `:name` one, a last `**` one or more, nothing else
AssertionError: expected [ Array(6) ] to strictly equal [ true, false, true, false, …(2) ]
- Expected
+ Received
-   false,
+   true,
 ❯ src/evals/account.test.ts:181:8
```

## Green

After `account.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/evals/account.test.ts > the account > matches a route by segment: `:name` one, a last `**` one or more, nothing else 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/evals/account.test.ts > the account > matches a route by segment: `:name` one, a last `**` one or more, nothing else 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/evals/account.test.ts > the account > matches a route by segment: `:name` one, a last `**` one or more, nothing else 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

## Reasons

- **Tests the item.** Matches a route by segment: `:name` one, a last `**` one or more, nothing else.
- **Real path.** The real eval harness (`evals/account.ts`, `runner.ts`, `compare.ts`, `cli.ts`) and the real tool catalogue over the account's fake routes; the AWS clients spied on, nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a last `**` matches zero segments too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
