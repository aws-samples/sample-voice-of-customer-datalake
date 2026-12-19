---
item: 7.616.00
test: voc-datalake/lambda/stream/src/assistant/plan/review-rules.test.ts::holdsReviews > reads sources that are not a record as: cannot tell
digest: 8446a0bc0876e68b22daf79a61e2b0448d855390263490a72f0f64360566c0c0
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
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

A deployment administrator can run the six judgement seats on Fable 5.2, off by default and only where the account's retention allows it; native Fable's follow-ups: the run and start dialogs grey Fab…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/plan/review-rules.test.ts -t '^holdsReviews > reads sources that are not a record as: cannot tell$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

Sources that are not a record are read as a count.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/plan/review-rules.ts b/voc-datalake/lambda/stream/src/assistant/plan/review-rules.ts
--- a/voc-datalake/lambda/stream/src/assistant/plan/review-rules.ts
+++ b/voc-datalake/lambda/stream/src/assistant/plan/review-rules.ts
@@ -82,7 +82,7 @@
  * does not know), so nothing is refused on it.
  */
 export function holdsReviews(body: unknown): boolean | undefined {
-  if (!isRecord(body) || body.is_partial === true || !isRecord(body.sources)) return undefined;
+  if (!isRecord(body) || body.is_partial === true) return undefined; // voc-eval break
   const counts = Object.values(body.sources);
   if (!counts.every((count) => typeof count === 'number')) return undefined;
   return counts.some((count) => count > 0);
```

## Red

```
     × reads sources that are not a record as: cannot tell 3ms
 Test Files  1 failed (1)
      Tests  1 failed | 17 skipped (18)
 FAIL  src/assistant/plan/review-rules.test.ts > holdsReviews > reads sources that are not a record as: cannot tell
AssertionError: expected false to be undefined
- Expected:
+ Received:
 ❯ src/assistant/plan/review-rules.test.ts:128:43
```

## Green

After `review-rules.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/assistant/plan/review-rules.test.ts > holdsReviews > reads sources that are not a record as: cannot tell 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

```
 ✓ src/assistant/plan/review-rules.test.ts > holdsReviews > reads sources that are not a record as: cannot tell 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

```
 ✓ src/assistant/plan/review-rules.test.ts > holdsReviews > reads sources that are not a record as: cannot tell 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

## Reasons

- **Tests the item.** Reads sources that are not a record as: cannot tell.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (sources that are not a record are read as a count), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.616.00's (voc-mp-d's P3-1 rule, its cases split into named tests at 06:51; the rule pre-judged GO at 22:28 and 06:15) at e25cf6149 with 7.616.00 in the tree.
