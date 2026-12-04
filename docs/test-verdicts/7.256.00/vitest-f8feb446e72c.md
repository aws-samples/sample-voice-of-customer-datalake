---
item: 7.256.00
test: voc-datalake/lambda/stream/src/evals/rubric-rules.test.ts::the page window, a table before a question, and the forms in their common dress > credits the page window the run sent to a read with no days, and the tools' default only when it sent none
digest: 190de516874d0be993f7e5474f685b50545c7769f496577b200b8a313025f63f
verdict: ACCEPT
evaluator: voc-eval/193
author: voc-mp-e/author
sha: 799cef20b
tree: 671bd55ff31a88c460262cbfaed846c50e832865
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/evals/rubric-rules.test.ts -t '^the page window, a table before a question, and the forms in their common dress > credits the page window the run sent to a read with no days, and the tools'"'"' default only when it sent none$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 001b68f1b, the carry's base.

## Break

In `rubric-claims.ts`, `const unread = claimed.filter((days) => !read.some((w) => (w.upTo ? days <= w.days : days ` becomes `const unread = claimed.filter((days) => !read.some((w) => (w.upTo ? days <= w.days : days ` (=== -> !==).

```diff
diff --git a/voc-datalake/lambda/stream/src/evals/rubric-claims.ts b/voc-datalake/lambda/stream/src/evals/rubric-claims.ts
--- a/voc-datalake/lambda/stream/src/evals/rubric-claims.ts
+++ b/voc-datalake/lambda/stream/src/evals/rubric-claims.ts
@@ -228,7 +228,7 @@
   const page = t.pageWindowDays ?? DEFAULT_TOOL_WINDOW;
   const claimed = t.texts.flatMap((text) => sentencesOf(text).flatMap(({ sentence, carried }) => windowsClaimed(sentence, page, carried)));
   const read = windowsRead(t);
-  const unread = claimed.filter((days) => !read.some((w) => (w.upTo ? days <= w.days : days === w.days)));
+  const unread = claimed.filter((days) => !read.some((w) => (w.upTo ? days <= w.days : days !== w.days)));
   const phrases = unread.map((days) => 'the last ' + String(days) + ' days').join(', ');
   const windows = read.map((w) => (w.upTo ? 'up to ' : '') + String(w.days)).join(', ') || 'none';
   return result('numbers_say_their_window', claimed.length > 0, unread.length === 0,
```

## Red

```
     × credits the page window the run sent to a read with no days, and the tools' default only when it sent none 9ms
 Test Files  1 failed (1)
      Tests  1 failed | 52 skipped (53)
 FAIL  src/evals/rubric-rules.test.ts > the page window, a table before a question, and the forms in their common dress > credits the page window the run sent to a read with no days, and the tools' default only when it sent none
AssertionError: expected [ false, true, false ] to strictly equal [ true, false, true ]
- Expected
+ Received
-   true,
+   false,
 ❯ src/evals/rubric-rules.test.ts:215:105
```

The failure is the test's own expectation, shown above.

## Green

After `rubric-claims.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/evals/rubric-rules.test.ts > the page window, a table before a question, and the forms in their common dress > credits the page window the run sent to a read with no days, and the tools' default only when it sent none 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 52 skipped (53)
```

```
 ✓ src/evals/rubric-rules.test.ts > the page window, a table before a question, and the forms in their common dress > credits the page window the run sent to a read with no days, and the tools' default only when it sent none 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 52 skipped (53)
```

```
 ✓ src/evals/rubric-rules.test.ts > the page window, a table before a question, and the forms in their common dress > credits the page window the run sent to a read with no days, and the tools' default only when it sent none 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 52 skipped (53)
```

## Reasons

- **Tests the item.** Credits the page window the run sent to a read with no days, and the tools' default only when it sent none.
- **Real path.** The real rubric (`evals/rubric.ts`, `rubric-core.ts`, `rubric-claims.ts`) and runner over the tests' own transcripts; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With that one change, the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
