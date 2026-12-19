---
item: 7.616.00
test: voc-datalake/lambda/stream/src/assistant/tools/client/propose-plan-reviews.test.ts::a document step the plan grounds beside the feedback (the route refuses no more) > with only the feedback is still refused there
digest: 1c8b729f5536549235ac7a37a7d2c2b27953c058bc707f4196bb1e093a97350b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/client/propose-plan-reviews.test.ts -t '^a document step the plan grounds beside the feedback \(the route refuses no more\) > with only the feedback is still refused there$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

Every document step is taken as grounded beside the feedback.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/plan/review-rules.ts b/voc-datalake/lambda/stream/src/assistant/plan/review-rules.ts
--- a/voc-datalake/lambda/stream/src/assistant/plan/review-rules.ts
+++ b/voc-datalake/lambda/stream/src/assistant/plan/review-rules.ts
@@ -47,7 +47,7 @@
 function groundedBesideFeedback(args: Readonly<Record<string, unknown>>): boolean {
   return ['persona_ids', 'document_ids'].some((key) => {
     const ids = args[key];
-    return Array.isArray(ids) && ids.length > 0;
+    return true; // voc-eval break
   });
 }
```

## Red

```
     × with only the feedback is still refused there 13ms
 Test Files  1 failed (1)
      Tests  1 failed | 7 skipped (8)
 FAIL  src/assistant/tools/client/propose-plan-reviews.test.ts > a document step the plan grounds beside the feedback (the route refuses no more) > with only the feedback is still refused there
AssertionError: expected [ [], +0 ] to strictly equal [ [ 's4' ], 1 ]
- Expected
+ Received
-   [
-     "s4",
-   ],
-   1,
+   [],
+   0,
 ❯ src/assistant/tools/client/propose-plan-reviews.test.ts:83:35
```

## Green

After `review-rules.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/assistant/tools/client/propose-plan-reviews.test.ts > a document step the plan grounds beside the feedback (the route refuses no more) > with only the feedback is still refused there 10ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

```
 ✓ src/assistant/tools/client/propose-plan-reviews.test.ts > a document step the plan grounds beside the feedback (the route refuses no more) > with only the feedback is still refused there 10ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

```
 ✓ src/assistant/tools/client/propose-plan-reviews.test.ts > a document step the plan grounds beside the feedback (the route refuses no more) > with only the feedback is still refused there 10ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

## Reasons

- **Tests the item.** With only the feedback is still refused there.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (every document step is taken as grounded beside the feedback), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.616.00's (voc-mp-d's P3-1 document exception, pre-judged GO at 06:1x) at e25cf6149 with 7.616.00 in the tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
