---
item: 7.256.00
test: voc-datalake/lambda/stream/src/evals/rubric-rules.test.ts::an exemption governs only what it is about > keeps a window an offer asks about, one said not to be read and the page's own; credits none from an all-time summary nor past a search's lookback
digest: 190de516874d0be993f7e5474f685b50545c7769f496577b200b8a313025f63f
verdict: ACCEPT
evaluator: voc-eval/193
author: voc-mp-c/author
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/evals/rubric-rules.test.ts -t '^an exemption governs only what it is about > keeps a window an offer asks about, one said not to be read and the page'"'"'s own; credits none from an all-time summary nor past a search'"'"'s lookback$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 001b68f1b, the carry's base.

## Break

In `rubric-claims.ts`, `const modal = words.some((subject, i) => OFFER_SUBJECTS.has(subject) && OFFER_MODALS.has(w` becomes `const modal = words.some((subject, i) => OFFER_SUBJECTS.has(subject) || OFFER_MODALS.has(w` (&& -> ||).

```diff
diff --git a/voc-datalake/lambda/stream/src/evals/rubric-claims.ts b/voc-datalake/lambda/stream/src/evals/rubric-claims.ts
--- a/voc-datalake/lambda/stream/src/evals/rubric-claims.ts
+++ b/voc-datalake/lambda/stream/src/evals/rubric-claims.ts
@@ -178,7 +178,7 @@
   const before = clauseBefore.slice(clauseBefore.lastIndexOf(':') + 1);
   const words = before.trim().split(/[^\w']+/);
   const verbAfter = (i: number) => words.slice(i, i + 4).find((word) => !isAdverb(word)) ?? '';
-  const modal = words.some((subject, i) => OFFER_SUBJECTS.has(subject) && OFFER_MODALS.has(words[i + 1] ?? '')
+  const modal = words.some((subject, i) => OFFER_SUBJECTS.has(subject) || OFFER_MODALS.has(words[i + 1] ?? '')
     && OPENERS.has(words[i - 1] ?? '') && verbAfter(i + 2) !== '' && !REPORT_VERBS.has(verbAfter(i + 2)));
   const willing = words.some((word, i) => WILLING.has(word) && words[i + 1] === 'to' && !REPORT_VERBS.has(words[i + 2] ?? ''));
   return modal || willing || OFFERS.some((phrase) => hasPhrase(before, phrase));
```

## Red

```
     × keeps a window an offer asks about, one said not to be read and the page's own; credits none from an all-time summary nor past a search's lookback 11ms
 Test Files  1 failed (1)
      Tests  1 failed | 52 skipped (53)
 FAIL  src/evals/rubric-rules.test.ts > an exemption governs only what it is about > keeps a window an offer asks about, one said not to be read and the page's own; credits none from an all-time summary nor past a search's lookback
AssertionError: expected [ true, true, true, true, true, false ] to strictly equal [ Array(6) ]
- Expected
+ Received
-   false,
+   true,
 ❯ src/evals/rubric-rules.test.ts:272:8
```

The failure is the test's own expectation, shown above.

## Green

After `rubric-claims.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/evals/rubric-rules.test.ts > an exemption governs only what it is about > keeps a window an offer asks about, one said not to be read and the page's own; credits none from an all-time summary nor past a search's lookback 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 52 skipped (53)
```

```
 ✓ src/evals/rubric-rules.test.ts > an exemption governs only what it is about > keeps a window an offer asks about, one said not to be read and the page's own; credits none from an all-time summary nor past a search's lookback 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 52 skipped (53)
```

```
 ✓ src/evals/rubric-rules.test.ts > an exemption governs only what it is about > keeps a window an offer asks about, one said not to be read and the page's own; credits none from an all-time summary nor past a search's lookback 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 52 skipped (53)
```

## Reasons

- **Tests the item.** Keeps a window an offer asks about, one said not to be read and the page's own; credits none from an all-time summary nor past a search's lookback.
- **Real path.** The real rubric (`evals/rubric.ts`, `rubric-core.ts`, `rubric-claims.ts`) and runner over the tests' own transcripts; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With that one change, the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
