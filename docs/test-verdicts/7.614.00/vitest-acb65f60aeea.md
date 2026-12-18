---
item: 7.614.00
test: voc-datalake/lambda/stream/src/assistant/tools/server/feedback-shape.test.ts::the dates a model reads (7.614.00: the chat called review dates "imported on") > leaves a date the record lacks out
digest: b879efb97c4845711c032fd1c9948f4f877ec04ca0e9a4b07d28e63b78607dde
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 227b080bb
tree: fac0c80e267ff9cb2eb1fe5819f42eac0a97954d
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The end-to-end pass on a test deployment, its bugs fixed: a workspace's export holds its own settings and Radar rows; the shared-data note names no projects once they are the workspace's own; the imp…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/server/feedback-shape.test.ts -t '^the dates a model reads \(7\.614\.00: the chat called review dates "imported on"\) > leaves a date the record lacks out$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The chat's item summary keeps the stored date names.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/server/feedback-shape.ts b/voc-datalake/lambda/stream/src/assistant/tools/server/feedback-shape.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/server/feedback-shape.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/server/feedback-shape.ts
@@ -73,7 +73,7 @@
  * on"): `source_created_at`, when the customer wrote it, as `review_date`; `date`, the day it was imported, as
  * `imported_on`.
  */
-const SUMMARY_DATE_NAMES: Readonly<Record<string, string>> = { source_created_at: 'review_date', date: 'imported_on' };
+const SUMMARY_DATE_NAMES: Readonly<Record<string, string>> = {};  // voc-eval break
 
 export function summarizeFeedback(record: Record<string, unknown>, textMax = 600): Record<string, unknown> {
   const picked = pick(withPlainReviewText(record), FEEDBACK_SUMMARY_FIELDS, textMax);
```

## Red

```
     × leaves a date the record lacks out 5ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
 FAIL  src/assistant/tools/server/feedback-shape.test.ts > the dates a model reads (7.614.00: the chat called review dates "imported on") > leaves a date the record lacks out
AssertionError: expected { feedback_id: 'f1', …(1) } to strictly equal { feedback_id: 'f1', …(1) }
- Expected
+ Received
+   "date": "2026-12-17",
-   "imported_on": "2026-12-17",
 ❯ src/assistant/tools/server/feedback-shape.test.ts:57:8
```

## Green

After `feedback-shape.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/assistant/tools/server/feedback-shape.test.ts > the dates a model reads (7.614.00: the chat called review dates "imported on") > leaves a date the record lacks out 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/assistant/tools/server/feedback-shape.test.ts > the dates a model reads (7.614.00: the chat called review dates "imported on") > leaves a date the record lacks out 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/assistant/tools/server/feedback-shape.test.ts > the dates a model reads (7.614.00: the chat called review dates "imported on") > leaves a date the record lacks out 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **Tests the item.** Leaves a date the record lacks out.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the chat's item summary keeps the stored date names), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 on voc-lead's 7.614.00 first commit (227b080bb, voc-mp-d's ten among it). The break is the one this test was pre-judged on (GO).
