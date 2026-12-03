---
item: 7.256.00
test: voc-datalake/lambda/stream/src/evals/rubric-rules.test.ts::a heading's blank line, bold, a reason's comma, a report after a colon, and adverbs after a copula > keeps a window a reason's comma, a semicolon or a suggestion sets apart from the count, a numbered how-to, and a counted question
digest: 1faa700ba9f8be9f8a686cc98af2412d6bfca459cd2a53f26b4442807c4e206f
verdict: ACCEPT
evaluator: voc-eval/169
author: voc-mp-c/author
sha: 001b68f1b
tree: b8b5d88db047e61efda4c4fcbbfb8b4722b8b24c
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/evals/rubric-rules.test.ts -t '^a heading'"'"'s blank line, bold, a reason'"'"'s comma, a report after a colon, and adverbs after a copula > keeps a window a reason'"'"'s comma, a semicolon or a suggestion sets apart from the count, a numbered how-to, and a counted question$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 001b68f1b, the carry's base.

## Break

In `rubric-claims.ts`, `const carried = heads(raw[i] ?? '', lines[i + 1] ?? '') && countedBelow(lines.slice(i + 1)` becomes `const carried = heads(raw[i] ?? '', lines[i + 1] ?? '') || countedBelow(lines.slice(i + 1)` (&& -> ||).

```diff
diff --git a/voc-datalake/lambda/stream/src/evals/rubric-claims.ts b/voc-datalake/lambda/stream/src/evals/rubric-claims.ts
--- a/voc-datalake/lambda/stream/src/evals/rubric-claims.ts
+++ b/voc-datalake/lambda/stream/src/evals/rubric-claims.ts
@@ -107,7 +107,7 @@
   const raw = QUOTED.reduce((rest, quote) => rest.replaceAll(quote, ''), text).toLowerCase().replaceAll('’', "'").split('\n');
   const lines = raw.map((line) => line.replaceAll(MARKUP, ''));
   return lines.flatMap((line, i) => {
-    const carried = heads(raw[i] ?? '', lines[i + 1] ?? '') && countedBelow(lines.slice(i + 1));
+    const carried = heads(raw[i] ?? '', lines[i + 1] ?? '') || countedBelow(lines.slice(i + 1));
     // Only the line's last sentence heads what is below it ("The search reaches the last 90 days. Here is all time:").
     const sentences = line.split(/(?<=[.!?])\s+/);
     return sentences.map((sentence, n) => ({ sentence, carried: carried && n === sentences.length - 1 }));
```

## Red

```
     × keeps a window a reason's comma, a semicolon or a suggestion sets apart from the count, a numbered how-to, and a counted question 9ms
 Test Files  1 failed (1)
      Tests  1 failed | 51 skipped (52)
 FAIL  src/evals/rubric-rules.test.ts > a heading's blank line, bold, a reason's comma, a report after a colon, and adverbs after a copula > keeps a window a reason's comma, a semicolon or a suggestion sets apart from the count, a numbered how-to, and a counted question
AssertionError: expected [ true, true, true, true, true, …(5) ] to strictly equal [ true, true, true, true, true, …(5) ]
- Expected
+ Received
-   true,
+   false,
 ❯ src/evals/rubric-rules.test.ts:452:49
```

The failure is the test's own expectation, shown above.

## Green

After `rubric-claims.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/evals/rubric-rules.test.ts > a heading's blank line, bold, a reason's comma, a report after a colon, and adverbs after a copula > keeps a window a reason's comma, a semicolon or a suggestion sets apart from the count, a numbered how-to, and a counted question 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 51 skipped (52)
```

```
 ✓ src/evals/rubric-rules.test.ts > a heading's blank line, bold, a reason's comma, a report after a colon, and adverbs after a copula > keeps a window a reason's comma, a semicolon or a suggestion sets apart from the count, a numbered how-to, and a counted question 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 51 skipped (52)
```

```
 ✓ src/evals/rubric-rules.test.ts > a heading's blank line, bold, a reason's comma, a report after a colon, and adverbs after a copula > keeps a window a reason's comma, a semicolon or a suggestion sets apart from the count, a numbered how-to, and a counted question 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 51 skipped (52)
```

## Reasons

- **Tests the item.** Keeps a window a reason's comma, a semicolon or a suggestion sets apart from the count, a numbered how-to, and a counted question.
- **Real path.** The real rubric (`evals/rubric.ts`, `rubric-core.ts`, `rubric-claims.ts`) and runner over the tests' own transcripts; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With that one change, the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
