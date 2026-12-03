---
item: 7.236.00
test: voc-datalake/frontend/src/assistant/planProgress/PlanProgress.component.test.tsx::PlanProgress — a step’s one retry > says why the step stopped and what it would run again, once
digest: b0aa9873069a2a15dd5988478a7be18be4ae800ea6cb08cffc8697c702566cb3
verdict: ACCEPT
evaluator: voc-eval/144
author: voc-mp-d/author
sha: 71a653659
tree: 2c74e0084f6f95f684c649131183df9b40c3aaad
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A failed plan step says why and offers one retry: the first failure a retry may get past (a write the API could not take, a timeout, the state machine's error) pauses the step on its one retry, its dependents waiting; a pinned retry re-sends exactly the write it sent (or the write the approver approved); refusals that would repeat are final, with no retry offered; a declined retry, a second failure or 30 minutes without an answer fails the step with its error, redacted and trimmed in the step, the journal and the summary; the web app shows the retry with its own copy, warns when a pinned retry writes again, and announces it as a failure, not an approval.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/assistant/planProgress/PlanProgress.component.test.tsx -t '^PlanProgress — a step’s one retry > says why the step stopped and what it would run again, once$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/frontend` and `lambda` were made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 71a653659, the carry's base.

## Break

A retry offer is shown as a paused write's approval.

```diff
diff --git a/voc-datalake/frontend/src/assistant/planProgress/PlanStepRow.tsx b/voc-datalake/frontend/src/assistant/planProgress/PlanStepRow.tsx
--- a/voc-datalake/frontend/src/assistant/planProgress/PlanStepRow.tsx
+++ b/voc-datalake/frontend/src/assistant/planProgress/PlanStepRow.tsx
@@ -37,7 +37,7 @@
  * error, which the row already shows above the card: its body is the retry's own text, never `pending.reason`.
  */
 function approvalCopy(pending: PlanPending, tool: string, t: TFunction) {
-  if (pending.retry) {
+  if (false) {
     // Pinned: exactly the write the step tried. As planned: the plan's step again (its free fields written anew).
     const body = pending.pinned ? t('plan.retry.body') : t('plan.retry.bodyPlanned')
     const fields = pending.pinned ? t('plan.retry.fields') : t('plan.retry.fieldsPlanned')
```

## Red

```
     × says why the step stopped and what it would run again, once 52ms
 Test Files  1 failed (1)
      Tests  1 failed | 19 skipped (20)
 FAIL  src/assistant/planProgress/PlanProgress.component.test.tsx > PlanProgress — a step’s one retry > says why the step stopped and what it would run again, once
TestingLibraryElementError: Unable to find an element with the text: This step failed. Run it again?. This could be because the text is broken up by multiple elements. In this case, you can provide a function for your text matcher to make your matcher more flexible.
 ❯ Object.getElementError node_modules/@testing-library/dom/dist/config.js:37:19
 ❯ src/assistant/planProgress/PlanProgress.component.test.tsx:124:25
```

The failure is the test's own expectation, shown above.

## Green

After `PlanStepRow.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/planProgress/PlanProgress.component.test.tsx > PlanProgress — a step’s one retry > says why the step stopped and what it would run again, once 50ms
 Test Files  1 passed (1)
      Tests  1 passed | 19 skipped (20)
```

```
 ✓ src/assistant/planProgress/PlanProgress.component.test.tsx > PlanProgress — a step’s one retry > says why the step stopped and what it would run again, once 49ms
 Test Files  1 passed (1)
      Tests  1 passed | 19 skipped (20)
```

```
 ✓ src/assistant/planProgress/PlanProgress.component.test.tsx > PlanProgress — a step’s one retry > says why the step stopped and what it would run again, once 49ms
 Test Files  1 passed (1)
      Tests  1 passed | 19 skipped (20)
```

## Reasons

- **Tests the item.** Says why the step stopped and what it would run again, once.
- **Real path.** The real `PlanProgress` and `planNoticeBetween`, with the app's own English strings; only the plans API client's answers are stubs answering as the API does.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a retry offer is shown as a paused write's approval), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
