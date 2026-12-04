---
item: 7.256.00
test: voc-datalake/lambda/stream/src/evals/rubric-rules.test.ts::the page window, a table before a question, and the forms in their common dress > reads a table's window though a question closes the answer, and none a sentence says was not read
digest: d79c18f83ea5804699d8cf20ef3ed9669f0d28f0bab5d2238abbad9a1b80be87
verdict: ACCEPT
evaluator: voc-eval/184
author: voc-mp-c/author
sha: 82e892345
tree: 340fd5a380ce7620eb893b9eca90586421765617
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The assistant eval harness's rubric gains two advisory rules from the live slips: numbers_say_their_window (a count's window is one a tool call read, by its days or its default, the page's own, or none claimed) and fields_not_invented (a connector's state said only of one that carries it), each read clause by clause with its exemptions (offers, questions, hedges, quotes, conditions); advisory, so a failing one does not lower the pass rate; each run's verdict reported beside its answer.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/evals/rubric-rules.test.ts -t '^the page window, a table before a question, and the forms in their common dress > reads a table'"'"'s window though a question closes the answer, and none a sentence says was not read$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 001b68f1b, the carry's base.

## Break

In `rubric-claims.ts`, `get_metrics: (days, args, page) => (days === 0 ? [] : [{ days: days ?? page, upTo: asText(` becomes `get_metrics: (days, args, page) => (days !== 0 ? [] : [{ days: days ?? page, upTo: asText(` (=== -> !==).

```diff
diff --git a/voc-datalake/lambda/stream/src/evals/rubric-claims.ts b/voc-datalake/lambda/stream/src/evals/rubric-claims.ts
--- a/voc-datalake/lambda/stream/src/evals/rubric-claims.ts
+++ b/voc-datalake/lambda/stream/src/evals/rubric-claims.ts
@@ -48,7 +48,7 @@
  *  all-time one, `days: 0`, credits none: its totals are all time); search_feedback reads at most its lookback (tools/feedback-scan.ts MAX_LOOKBACK_DAYS,
  *  as its spec tells the model); search_feature_requests with none (or 0) reads all time. */
 const WINDOWS_OF: Readonly<Record<string, (days: number | undefined, args: unknown, page: number) => WindowRead[]>> = {
-  get_metrics: (days, args, page) => (days === 0 ? [] : [{ days: days ?? page, upTo: asText(fieldOf(args, 'metric')) === 'summary' }]),
+  get_metrics: (days, args, page) => (days !== 0 ? [] : [{ days: days ?? page, upTo: asText(fieldOf(args, 'metric')) === 'summary' }]),
   search_feedback: (days, _args, page) => (days === 0 ? [] : [exactly(Math.min(days ?? page, MAX_LOOKBACK_DAYS))]),
   get_urgent_feedback: (_days, _args, page) => [exactly(page)],
   list_feedback: (_days, _args, page) => [exactly(page)],
```

## Red

```
     × reads a table's window though a question closes the answer, and none a sentence says was not read 72ms
 Test Files  1 failed (1)
      Tests  1 failed | 52 skipped (53)
 FAIL  src/evals/rubric-rules.test.ts > the page window, a table before a question, and the forms in their common dress > reads a table's window though a question closes the answer, and none a sentence says was not read
AssertionError: expected [ Array(6) ] to strictly equal [ false, true, true, true, true, true ]
- Expected
+ Received
-   true,
+   false,
 ❯ src/evals/rubric-rules.test.ts:230:8
```

The failure is the test's own expectation, shown above.

## Green

After `rubric-claims.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/evals/rubric-rules.test.ts > the page window, a table before a question, and the forms in their common dress > reads a table's window though a question closes the answer, and none a sentence says was not read 12ms
 Test Files  1 passed (1)
      Tests  1 passed | 52 skipped (53)
```

```
 ✓ src/evals/rubric-rules.test.ts > the page window, a table before a question, and the forms in their common dress > reads a table's window though a question closes the answer, and none a sentence says was not read 36ms
 Test Files  1 passed (1)
      Tests  1 passed | 52 skipped (53)
```

```
 ✓ src/evals/rubric-rules.test.ts > the page window, a table before a question, and the forms in their common dress > reads a table's window though a question closes the answer, and none a sentence says was not read 13ms
 Test Files  1 passed (1)
      Tests  1 passed | 52 skipped (53)
```

## Reasons

- **Tests the item.** Reads a table's window though a question closes the answer, and none a sentence says was not read.
- **Real path.** The real rubric (`evals/rubric.ts`, `rubric-core.ts`, `rubric-claims.ts`) and runner over the tests' own transcripts; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With that one change, the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
