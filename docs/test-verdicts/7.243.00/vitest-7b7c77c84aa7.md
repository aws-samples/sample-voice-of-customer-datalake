---
item: 7.243.00
test: voc-datalake/lambda/stream/src/evals/account.test.ts::the account > holds a case's reviews as its feedback: the list, an item by id and the summary agree with the search
digest: 82c90b06ea8fd5478797261fedda2c017b9286d1ccde3b4b08c0c7f866ca1728
verdict: ACCEPT
evaluator: voc-eval/154
author: voc-mp-c/author
sha: f4fd28f5a
tree: c571df8d8ffefdd9fd0995832732c181516a0734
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/evals/account.test.ts -t '^the account > holds a case'"'"'s reviews as its feedback: the list, an item by id and the summary agree with the search$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at f4fd28f5a, the carry's base.

## Break

A case's reviews are not the account's feedback.

```diff
diff --git a/voc-datalake/lambda/stream/src/evals/account.ts b/voc-datalake/lambda/stream/src/evals/account.ts
--- a/voc-datalake/lambda/stream/src/evals/account.ts
+++ b/voc-datalake/lambda/stream/src/evals/account.ts
@@ -143,7 +143,7 @@
  */
 export function accountFor(evalCase: EvalCase): readonly AccountRoute[] {
   const rows = feedbackRows(evalCase);
-  if (rows.length === 0) return ACCOUNT;
+  if (rows.length >= 0) return ACCOUNT;
   // A review by its id; any other `/feedback/<x>` (urgent, entities, access, an id it does not hold) as the account answers it.
   const byId = (call: ApiCall): unknown => rows.find((row) => call.path === `/feedback/${String(row.feedback_id)}`)
     ?? accountAnswer(ACCOUNT, call)?.answer;
```

## Red

```
     × holds a case's reviews as its feedback: the list, an item by id and the summary agree with the search 10ms
 Test Files  1 failed (1)
      Tests  1 failed | 15 skipped (16)
 FAIL  src/evals/account.test.ts > the account > holds a case's reviews as its feedback: the list, an item by id and the summary agree with the search
AssertionError: expected [ …(4) ] to strictly equal [ { feedback_id: 'fb_2', …(2) }, …(3) ]
- Expected
+ Received
-   {
-     "feedback_id": "fb_2",
-     "original_text": "Lid sticks.",
-     "source_platform": "app_reviews_ios",
+   AssistantToolError {
+     "message": "Not found.",
+     "statusCode": 404,
+     "name": "AssistantToolError",
+     "code": "not_found",
+     "serverCode": undefined,
+     "automations": [],
-     "total_feedback": 2,
+     "total_feedback": 0,
 ❯ src/evals/account.test.ts:197:8
```

The failure is the test's own expectation, shown above.

## Green

After `account.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/evals/account.test.ts > the account > holds a case's reviews as its feedback: the list, an item by id and the summary agree with the search 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/evals/account.test.ts > the account > holds a case's reviews as its feedback: the list, an item by id and the summary agree with the search 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/evals/account.test.ts > the account > holds a case's reviews as its feedback: the list, an item by id and the summary agree with the search 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

## Reasons

- **Tests the item.** Holds a case's reviews as its feedback: the list, an item by id and the summary agree with the search.
- **Real path.** The real eval harness (`evals/account.ts`, `runner.ts`, `compare.ts`, `cli.ts`) and the real tool catalogue over the account's fake routes; the AWS clients spied on, nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a case's reviews are not the account's feedback), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
