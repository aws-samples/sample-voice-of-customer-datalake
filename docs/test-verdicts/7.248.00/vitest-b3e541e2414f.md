---
item: 7.248.00
test: voc-datalake/lambda/stream/src/plan-step/choose-step.test.ts::a choosing step > fails for good on a pick outside the approved list
digest: 3fe0b68b6161aefb0184838c1ab05f25e35afbab674022d4c53f8da0dbee0961
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 956c28fc7
tree: 8e1f81c183e76440024dc8e7201293b674185a81
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A plan can let one step pick among options the user approved: a choosing step (a think step with `choose_from`, 2-8 candidates with distinct ids, each an approved feature idea or persona instructions with no placeholder) reads the feedback and picks one with `choose_candidate` (an enum of the ids); it outputs the candidate's approved text, its id and the model's reason, and a pick outside the list, an edited text or no pick fails it for good; its text fills only the one field it was written for, whole; the conductor checks the pick again and stores the approved text as written; the plan card shows every candidate in full and the finished step labels the pick, its text and the reason, each as written.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/plan-step/choose-step.test.ts -t '^a choosing step > fails for good on a pick outside the approved list$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 4f8698fd3, the carry's base.

## Break

A pick outside the list takes the first candidate.

```diff
diff --git a/voc-datalake/lambda/stream/src/plan-step/choose.ts b/voc-datalake/lambda/stream/src/plan-step/choose.ts
--- a/voc-datalake/lambda/stream/src/plan-step/choose.ts
+++ b/voc-datalake/lambda/stream/src/plan-step/choose.ts
@@ -45,7 +45,7 @@
 
 /** The step's answer to a pick: the definition's candidate, or a final failure for an id outside the list. */
 export function choiceAnswer(candidates: readonly Candidate[], pick: Record<string, unknown>): PlanStepResult {
-  const chosen = candidates.find((candidate) => candidate.id === pick.candidate);
+  const chosen = candidates.find((candidate) => candidate.id === pick.candidate) ?? candidates[0];
   if (chosen === undefined) {
     const named = typeof pick.candidate === 'string' && CANDIDATE_ID_RE.test(pick.candidate) ? pick.candidate : undefined;
     return finalFailure(named === undefined ? 'The choosing step picked an option that is not on its approved list.'
```

## Red

```
     × fails for good on a pick outside the approved list 14ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
 FAIL  src/plan-step/choose-step.test.ts > a choosing step > fails for good on a pick outside the approved list
AssertionError: expected { status: 'done', …(2) } to strictly equal { status: 'failed', final: true, …(2) }
- Expected
+ Received
-   "error": "The choosing step picked loyalty, which is not one of its approved options.",
-   "final": true,
-   "status": "failed",
+   "outputs": {
+     "choice": "refunds",
+     "feature_idea": "Refunds paid within two days, from the Example Air reviews only",
+     "reason": "r",
+   },
+   "status": "done",
 ❯ src/plan-step/choose-step.test.ts:94:46
```

## Green

After `choose.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/plan-step/choose-step.test.ts > a choosing step > fails for good on a pick outside the approved list 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/plan-step/choose-step.test.ts > a choosing step > fails for good on a pick outside the approved list 11ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/plan-step/choose-step.test.ts > a choosing step > fails for good on a pick outside the approved list 10ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **Tests the item.** Fails for good on a pick outside the approved list.
- **Real path.** The real plan rules (`shared/plan_schema.py`, `plan/choice-rules.ts`), the choose step and think loop, the conductor over the suite's moto tables, and the real plan card and step result; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a pick outside the list takes the first candidate), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/248 on voc-lead's train 7.625.00 (at 956c28fc7, tree 8e1f81c1): train 7.625.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
