---
item: 7.616.00
test: voc-datalake/lambda/stream/src/assistant/plan/review-rules.test.ts::jobsWithoutImport > still names a job behind a run with no wait, or beside an import it does not wait for
digest: 8446a0bc0876e68b22daf79a61e2b0448d855390263490a72f0f64360566c0c0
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/plan/review-rules.test.ts -t '^jobsWithoutImport > still names a job behind a run with no wait, or beside an import it does not wait for$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

An import anywhere in the plan counts, not only before the job.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/plan/review-rules.ts b/voc-datalake/lambda/stream/src/assistant/plan/review-rules.ts
--- a/voc-datalake/lambda/stream/src/assistant/plan/review-rules.ts
+++ b/voc-datalake/lambda/stream/src/assistant/plan/review-rules.ts
@@ -62,7 +62,7 @@
   return plan.steps
     .filter((step) => step.kind === 'write' && FEEDBACK_JOB_TOOLS.includes(step.write.tool)
       && !(step.write.tool === 'generate_document' && groundedBesideFeedback(step.write.args)))
-    .filter((step) => ![...(ancestors.get(step.id) ?? [])].some((id) => imports.has(id)))
+    .filter(() => imports.size === 0) // voc-eval break
     .map((step) => step.id);
 }
```

## Red

```
     × still names a job behind a run with no wait, or beside an import it does not wait for 5ms
 Test Files  1 failed (1)
      Tests  1 failed | 17 skipped (18)
 FAIL  src/assistant/plan/review-rules.test.ts > jobsWithoutImport > still names a job behind a run with no wait, or beside an import it does not wait for
AssertionError: expected [] to strictly equal [ 's2', 's4' ]
- Expected
+ Received
- [
-   "s2",
-   "s4",
- ]
+ []
 ❯ src/assistant/plan/review-rules.test.ts:58:39
```

## Green

After `review-rules.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/assistant/plan/review-rules.test.ts > jobsWithoutImport > still names a job behind a run with no wait, or beside an import it does not wait for 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

```
 ✓ src/assistant/plan/review-rules.test.ts > jobsWithoutImport > still names a job behind a run with no wait, or beside an import it does not wait for 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

```
 ✓ src/assistant/plan/review-rules.test.ts > jobsWithoutImport > still names a job behind a run with no wait, or beside an import it does not wait for 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

## Reasons

- **Tests the item.** Still names a job behind a run with no wait, or beside an import it does not wait for.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (an import anywhere in the plan counts, not only before the job), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28) at e25cf6149 with 7.616.00 in the tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
