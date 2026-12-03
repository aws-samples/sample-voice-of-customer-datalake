---
item: 7.260.00
test: voc-datalake/lambda/stream/src/evals/account-breakdown.test.ts::a case's reviews in the breakdowns > counts only the reviews of the sources a call filters on (a comma list too), the feedback list as the metrics, and none for a source the case has none of
digest: 4b9d6ad4f1e679249ced28a57bcfe53366a2bfbdc9e01f51af186066f1c2416f
verdict: ACCEPT
evaluator: voc-eval/174
author: voc-mp-c/author
sha: 7dca3a827
tree: 9b0bdb188bc7ef5ab67483889bfd9d2303dc1442
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

In the eval harness's account, a case with reviews has them in the breakdown metrics too: sources, categories, sentiment and personas count them as the metrics handler would, over the call's source filter, the feedback list too; a case with none is the quiet account.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/evals/account-breakdown.test.ts -t '^a case'"'"'s reviews in the breakdowns > counts only the reviews of the sources a call filters on \(a comma list too\), the feedback list as the metrics, and none for a source the case has none of$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 7dca3a827, the carry's base.

## Break

A call's source filter is ignored: every review is counted.

```diff
diff --git a/voc-datalake/lambda/stream/src/evals/account.ts b/voc-datalake/lambda/stream/src/evals/account.ts
--- a/voc-datalake/lambda/stream/src/evals/account.ts
+++ b/voc-datalake/lambda/stream/src/evals/account.ts
@@ -144,7 +144,7 @@
 function rowsFor(rows: readonly Record<string, unknown>[], call: ApiCall): Record<string, unknown>[] {
   const source = call.query?.source;
   const wanted = typeof source === 'string' ? source.split(',').map((part) => part.trim()).filter((part) => part !== '') : [];
-  return wanted.length === 0 ? [...rows] : rows.filter((row) => wanted.includes(String(row.source_platform)));
+  return [...rows];
 }
 
 /** Rows counted by source, most first (the metrics handler's `_ranked`). */
```

## Red

```
     × counts only the reviews of the sources a call filters on (a comma list too), the feedback list as the metrics, and none for a source the case has none of 11ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
 FAIL  src/evals/account-breakdown.test.ts > a case's reviews in the breakdowns > counts only the reviews of the sources a call filters on (a comma list too), the feedback list as the metrics, and none for a source the case has none of
AssertionError: expected [ { period_days: 30, …(4) }, …(3) ] to match object [ …(4) ]
- Expected
+ Received
-       "neutral": 1,
+       "neutral": 3,
-     "total": 1,
+     "total": 3,
-     "total_feedback": 1,
+     "total_feedback": 3,
 ❯ src/evals/account-breakdown.test.ts:50:8
```

The failure is the test's own expectation, shown above.

## Green

After `account.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/evals/account-breakdown.test.ts > a case's reviews in the breakdowns > counts only the reviews of the sources a call filters on (a comma list too), the feedback list as the metrics, and none for a source the case has none of 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/evals/account-breakdown.test.ts > a case's reviews in the breakdowns > counts only the reviews of the sources a call filters on (a comma list too), the feedback list as the metrics, and none for a source the case has none of 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/evals/account-breakdown.test.ts > a case's reviews in the breakdowns > counts only the reviews of the sources a call filters on (a comma list too), the feedback list as the metrics, and none for a source the case has none of 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **Tests the item.** Counts only the reviews of the sources a call filters on (a comma list too), the feedback list as the metrics, and none for a source the case has none of.
- **Real path.** The real eval account (`evals/account.ts`) through the harness's tool deps; nothing of the answers under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a call's source filter is ignored: every review is counted), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
