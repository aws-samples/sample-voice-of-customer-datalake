---
item: 7.270.00
test: voc-datalake/lambda/stream/src/evals/rubric-rules.test.ts::numbers_say_their_window > scores a run with no page window on the stream's own default window (DEFAULT_WINDOW_DAYS)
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

The eval's window rule scores a run with no page window on the stream's one default (DEFAULT_WINDOW_DAYS, 14), not its own 30, and the search engine, with no window named, walks that default too.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/evals/rubric-rules.test.ts -t '^numbers_say_their_window > scores a run with no page window on the stream'"'"'s own default window \(DEFAULT_WINDOW_DAYS\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 82e892345, the carry's base.

## Break

The eval's window rule keeps its own 30 days for a run with no page window.

```diff
diff --git a/voc-datalake/lambda/stream/src/evals/rubric-claims.ts b/voc-datalake/lambda/stream/src/evals/rubric-claims.ts
--- a/voc-datalake/lambda/stream/src/evals/rubric-claims.ts
+++ b/voc-datalake/lambda/stream/src/evals/rubric-claims.ts
@@ -63,7 +63,7 @@
 const WINDOW = /\b(?:last|past|previous) (\d{1,4}|\d{1,3},\d{3})(?: calendar)? (days?|weeks?)\b/gi;
 
 /** The tools' own window with no page window: the stream's one default (assistant/contract.ts, 7.266.00). */
-const DEFAULT_TOOL_WINDOW = DEFAULT_WINDOW_DAYS;
+const DEFAULT_TOOL_WINDOW = 30;
 
 /** The windows the run's read tools read (a call that failed read none). */
 function windowsRead(t: Transcript): WindowRead[] {
```

## Red

```
     × scores a run with no page window on the stream's own default window (DEFAULT_WINDOW_DAYS) 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 52 skipped (53)
 FAIL  src/evals/rubric-rules.test.ts > numbers_say_their_window > scores a run with no page window on the stream's own default window (DEFAULT_WINDOW_DAYS)
AssertionError: expected [ true, true ] to strictly equal [ true, false ]
- Expected
+ Received
-   false,
+   true,
 ❯ src/evals/rubric-rules.test.ts:58:106
```

The failure is the test's own expectation, shown above.

## Green

After `rubric-claims.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/evals/rubric-rules.test.ts > numbers_say_their_window > scores a run with no page window on the stream's own default window (DEFAULT_WINDOW_DAYS) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 52 skipped (53)
```

```
 ✓ src/evals/rubric-rules.test.ts > numbers_say_their_window > scores a run with no page window on the stream's own default window (DEFAULT_WINDOW_DAYS) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 52 skipped (53)
```

```
 ✓ src/evals/rubric-rules.test.ts > numbers_say_their_window > scores a run with no page window on the stream's own default window (DEFAULT_WINDOW_DAYS) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 52 skipped (53)
```

## Reasons

- **Tests the item.** Scores a run with no page window on the stream's own default window (DEFAULT_WINDOW_DAYS).
- **Real path.** The real eval rubric (`evals/rubric-claims.ts`) over the test's own transcripts, and the real search engine (`tools/search-feedback.ts`) over the suite's date-aware fake document client, which records each day partition it is asked for; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the eval's window rule keeps its own 30 days for a run with no page window), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
