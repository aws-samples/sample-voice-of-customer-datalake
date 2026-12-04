---
item: 7.256.00
test: voc-datalake/lambda/stream/src/evals/rubric-rules.test.ts::an exemption governs only what it is about > catches the slip beside an offer or a negation in another clause or word ("I can see", "let me know if", "Not counting")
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/evals/rubric-rules.test.ts -t '^an exemption governs only what it is about > catches the slip beside an offer or a negation in another clause or word \("I can see", "let me know if", "Not counting"\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 001b68f1b, the carry's base.

## Break

In `rubric-claims.ts`, `const question = clause.whole.trimEnd().endsWith('?') || (sentence.trimEnd().endsWith('?')` becomes `const question = clause.whole.trimEnd().endsWith('?') || (sentence.trimEnd().endsWith('?')` (&& -> ||).

```diff
diff --git a/voc-datalake/lambda/stream/src/evals/rubric-claims.ts b/voc-datalake/lambda/stream/src/evals/rubric-claims.ts
--- a/voc-datalake/lambda/stream/src/evals/rubric-claims.ts
+++ b/voc-datalake/lambda/stream/src/evals/rubric-claims.ts
@@ -208,7 +208,7 @@
   const clause = clauseAt(sentence, at, end);
   const counted = carried || /\d/.test(stretchAt(sentence, at, end));
   // A question split by a comma ("Do you want the last 90 days, or all 1,015?") asks of a window its clause does not count.
-  const question = clause.whole.trimEnd().endsWith('?') || (sentence.trimEnd().endsWith('?') && !/\d/.test(clause.rest));
+  const question = clause.whole.trimEnd().endsWith('?') || (sentence.trimEnd().endsWith('?') || !/\d/.test(clause.rest));
   const pageOwn = PAGE_WORDS.some((word) => hasPhrase(clause.whole, word)) && claimedDays(window) === page;
   return counted && !question && !offered(clause.before) && !pageOwn && !negated(clause.before);
 }
```

## Red

```
     × catches the slip beside an offer or a negation in another clause or word ("I can see", "let me know if", "Not counting") 14ms
 Test Files  1 failed (1)
      Tests  1 failed | 52 skipped (53)
 FAIL  src/evals/rubric-rules.test.ts > an exemption governs only what it is about > catches the slip beside an offer or a negation in another clause or word ("I can see", "let me know if", "Not counting")
AssertionError: expected [ false, false, true, false, …(3) ] to strictly equal [ false, false, false, false, …(3) ]
- Expected
+ Received
-   false,
+   true,
 ❯ src/evals/rubric-rules.test.ts:267:8
```

The failure is the test's own expectation, shown above.

## Green

After `rubric-claims.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/evals/rubric-rules.test.ts > an exemption governs only what it is about > catches the slip beside an offer or a negation in another clause or word ("I can see", "let me know if", "Not counting") 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 52 skipped (53)
```

```
 ✓ src/evals/rubric-rules.test.ts > an exemption governs only what it is about > catches the slip beside an offer or a negation in another clause or word ("I can see", "let me know if", "Not counting") 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 52 skipped (53)
```

```
 ✓ src/evals/rubric-rules.test.ts > an exemption governs only what it is about > catches the slip beside an offer or a negation in another clause or word ("I can see", "let me know if", "Not counting") 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 52 skipped (53)
```

## Reasons

- **Tests the item.** Catches the slip beside an offer or a negation in another clause or word ("I can see", "let me know if", "Not counting").
- **Real path.** The real rubric (`evals/rubric.ts`, `rubric-core.ts`, `rubric-claims.ts`) and runner over the tests' own transcripts; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With that one change, the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
