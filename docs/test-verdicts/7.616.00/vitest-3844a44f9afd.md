---
item: 7.616.00
test: voc-datalake/lambda/stream/src/assistant/plan/review-rules.test.ts::a document step grounded beside the feedback > is still the feedback alone with a whole-list placeholder, which resolves to a string the step refuses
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/plan/review-rules.test.ts -t '^a document step grounded beside the feedback > is still the feedback alone with a whole-list placeholder, which resolves to a string the step refuses$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

A whole-list placeholder grounds a document.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/plan/review-rules.ts b/voc-datalake/lambda/stream/src/assistant/plan/review-rules.ts
--- a/voc-datalake/lambda/stream/src/assistant/plan/review-rules.ts
+++ b/voc-datalake/lambda/stream/src/assistant/plan/review-rules.ts
@@ -47,7 +47,7 @@
 function groundedBesideFeedback(args: Readonly<Record<string, unknown>>): boolean {
   return ['persona_ids', 'document_ids'].some((key) => {
     const ids = args[key];
-    return Array.isArray(ids) && ids.length > 0;
+    return (Array.isArray(ids) && ids.length > 0) || typeof ids === 'string'; // voc-eval break
   });
 }
```

## Red

```
     × is still the feedback alone with a whole-list placeholder, which resolves to a string the step refuses 5ms
 Test Files  1 failed (1)
      Tests  1 failed | 17 skipped (18)
 FAIL  src/assistant/plan/review-rules.test.ts > a document step grounded beside the feedback > is still the feedback alone with a whole-list placeholder, which resolves to a string the step refuses
AssertionError: expected [ 's2' ] to strictly equal [ 's2', 's4' ]
- Expected
+ Received
-   "s4",
 ❯ src/assistant/plan/review-rules.test.ts:91:88
```

## Green

After `review-rules.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/assistant/plan/review-rules.test.ts > a document step grounded beside the feedback > is still the feedback alone with a whole-list placeholder, which resolves to a string the step refuses 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

```
 ✓ src/assistant/plan/review-rules.test.ts > a document step grounded beside the feedback > is still the feedback alone with a whole-list placeholder, which resolves to a string the step refuses 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

```
 ✓ src/assistant/plan/review-rules.test.ts > a document step grounded beside the feedback > is still the feedback alone with a whole-list placeholder, which resolves to a string the step refuses 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

## Reasons

- **Tests the item.** Is still the feedback alone with a whole-list placeholder, which resolves to a string the step refuses.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a whole-list placeholder grounds a document), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.616.00's (voc-mp-d's P3-1 rule, its cases split into named tests at 06:51; the rule pre-judged GO at 22:28 and 06:15) at e25cf6149 with 7.616.00 in the tree.
