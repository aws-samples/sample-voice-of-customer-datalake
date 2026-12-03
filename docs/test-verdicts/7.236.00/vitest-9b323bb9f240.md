---
item: 7.236.00
test: voc-datalake/frontend/src/assistant/planProgress/planProgress.test.ts::planNoticeBetween > a step that stopped and offers its retry announces a failure, not an approval
digest: 453a2510e55a8c32442c7395507f06238032e85e86de8d9ea5623adf6d1e814d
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/assistant/planProgress/planProgress.test.ts -t '^planNoticeBetween > a step that stopped and offers its retry announces a failure, not an approval$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/frontend` and `lambda` were made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 71a653659, the carry's base.

## Break

A step newly waiting on its retry is announced as an approval.

```diff
diff --git a/voc-datalake/frontend/src/assistant/planProgress/usePlanProgress.ts b/voc-datalake/frontend/src/assistant/planProgress/usePlanProgress.ts
--- a/voc-datalake/frontend/src/assistant/planProgress/usePlanProgress.ts
+++ b/voc-datalake/frontend/src/assistant/planProgress/usePlanProgress.ts
@@ -32,7 +32,7 @@
   const newlyWaiting = after.steps.filter((s) => s.status === 'needs_approval' && !waitingBefore.has(s.id))
   if (newlyWaiting.length === 0) return null
   // A failed step's retry says it failed; a paused write asks for its approval.
-  return newlyWaiting.every((s) => s.pending?.retry === true) ? 'retry' : 'approval'
+  return newlyWaiting.every((s) => s.pending?.retry === true) ? 'approval' : 'approval'
 }
 
 function useAnnounceChanges(plan: PlanView | undefined, onOpen: () => void): void {
```

## Red

```
     × a step that stopped and offers its retry announces a failure, not an approval 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 9 skipped (10)
 FAIL  src/assistant/planProgress/planProgress.test.ts > planNoticeBetween > a step that stopped and offers its retry announces a failure, not an approval
AssertionError: expected 'approval' to be 'retry' // Object.is equality
Expected: "retry"
Received: "approval"
 ❯ src/assistant/planProgress/planProgress.test.ts:37:147
```

The failure is the test's own expectation, shown above.

## Green

After `usePlanProgress.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/planProgress/planProgress.test.ts > planNoticeBetween > a step that stopped and offers its retry announces a failure, not an approval 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

```
 ✓ src/assistant/planProgress/planProgress.test.ts > planNoticeBetween > a step that stopped and offers its retry announces a failure, not an approval 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

```
 ✓ src/assistant/planProgress/planProgress.test.ts > planNoticeBetween > a step that stopped and offers its retry announces a failure, not an approval 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

## Reasons

- **Tests the item.** A step that stopped and offers its retry announces a failure, not an approval.
- **Real path.** The real `PlanProgress` and `planNoticeBetween`, with the app's own English strings; only the plans API client's answers are stubs answering as the API does.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a step newly waiting on its retry is announced as an approval), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
