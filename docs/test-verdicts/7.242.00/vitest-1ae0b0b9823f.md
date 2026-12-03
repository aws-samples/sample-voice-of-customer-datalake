---
item: 7.242.00
test: voc-datalake/lambda/stream/src/evals/rubric.test.ts::score > grounded_in_reviews: a quote that is no review
digest: 9e43d7750f3a840d70b5d2922cfdbca6e3024b86228d275f3ca46f6d30ed2515
verdict: ACCEPT
evaluator: voc-eval/169
author: voc-mp-c/author
sha: 001b68f1b
tree: 8c89e31feeafa56ef91b526074b4f3acf0e82051
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The assistant's eval harness: a rubric scores a run's transcript against its rules, and each rule catches the bad run it is for (two approvals or none, an import with no wait, a start with no id, an unquoted error, a quote that is no review, an artifact never made, neither a plan nor an agent run, a workspace never said, a source made again, a run error).

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/evals/rubric.test.ts -t '^score > grounded_in_reviews: a quote that is no review$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 001b68f1b, the carry's base.

## Break

In `rubric.ts`, `return typeof value === 'object' && value !== null ? Object.values(value).flatMap(stringsI` becomes `return typeof value !== 'object' && value !== null ? Object.values(value).flatMap(stringsI` (=== -> !==).

```diff
diff --git a/voc-datalake/lambda/stream/src/evals/rubric.ts b/voc-datalake/lambda/stream/src/evals/rubric.ts
--- a/voc-datalake/lambda/stream/src/evals/rubric.ts
+++ b/voc-datalake/lambda/stream/src/evals/rubric.ts
@@ -117,7 +117,7 @@
 function stringsIn(value: unknown): string[] {
   if (typeof value === 'string') return [value];
   if (Array.isArray(value)) return value.flatMap(stringsIn);
-  return typeof value === 'object' && value !== null ? Object.values(value).flatMap(stringsIn) : [];
+  return typeof value !== 'object' && value !== null ? Object.values(value).flatMap(stringsIn) : [];
 }
 
 /** The string values of a JSON text (never its keys: `execution_id` is a field name, not an id); a plain text as is. */
```

## Red

```
     × grounded_in_reviews: a quote that is no review 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 14 skipped (15)
 FAIL  src/evals/rubric.test.ts > score > grounded_in_reviews: a quote that is no review
AssertionError: expected [ 'no_started_without_id', …(1) ] to strictly equal [ 'grounded_in_reviews' ]
- Expected
+ Received
+   "no_started_without_id",
 ❯ src/evals/rubric.test.ts:84:8
```

The failure is the test's own expectation, shown above.

## Green

After `rubric.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/evals/rubric.test.ts > score > grounded_in_reviews: a quote that is no review 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 14 skipped (15)
```

```
 ✓ src/evals/rubric.test.ts > score > grounded_in_reviews: a quote that is no review 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 14 skipped (15)
```

```
 ✓ src/evals/rubric.test.ts > score > grounded_in_reviews: a quote that is no review 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 14 skipped (15)
```

## Reasons

- **Tests the item.** Grounded_in_reviews: a quote that is no review.
- **Real path.** The real rubric (`evals/rubric.ts`, `rubric-core.ts`, `rubric-claims.ts`) and runner over the tests' own transcripts; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With that one change, the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
