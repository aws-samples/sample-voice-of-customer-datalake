---
item: 7.251.00
test: voc-datalake/lambda/stream/src/assistant/tools/guidance-one-plan.test.ts::the one-plan guidance > fits that room to the caps: a run and a wait per import, three jobs with a wait each, two more steps
digest: 40a59d7cd6b40b8ea441539394a834f0858023917fd5f5bdd735fb703114abb1
verdict: ACCEPT
evaluator: voc-eval/190
author: voc-mp-e/author
sha: da712ce10
tree: 111ffe1a496c36b3dfb93c37d28e1878214e18e2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The assistant asks for one plan, and one approval, when a request imports a company's reviews, finds its top issue and makes a project with personas, a PR/FAQ and a prototype for it: the one-plan guidance builds a connector per app or page, one run and one wait per kind of source, one choosing step reading each source with list_feedback, then the jobs each with its wait, as many imports and connectors as the caps leave, no PRD (said and offered afterwards), never a connector run as a step of its own; a plan with more than 6 steps that start a background job is refused at proposal in both validators (after the step-kind counts), and the plan catalogue tells the planner so.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/guidance-one-plan.test.ts -t '^the one-plan guidance > fits that room to the caps: a run and a wait per import, three jobs with a wait each, two more steps$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 5341ee683, the carry's base.

## Break

The one-plan guidance names one more import than the caps leave.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts b/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts
@@ -34,7 +34,7 @@
 /** The project and the choosing step, beside the generation jobs and their waits. */
 const ONE_PLAN_OTHER_STEPS = 2;
 /** Imports one plan runs (one run_source and its wait per kind of source), under the jobs and waits caps. */
-export const ONE_PLAN_RUNS = Math.min(PLAN_LIMITS.jobs, PLAN_LIMITS.waits) - ONE_PLAN_JOBS;
+export const ONE_PLAN_RUNS = Math.min(PLAN_LIMITS.jobs, PLAN_LIMITS.waits) - ONE_PLAN_JOBS + 1;
 /** Connectors (apps or review pages) one plan creates beside those runs, under the writes and steps caps. */
 export const ONE_PLAN_CONNECTORS = Math.min(
   PLAN_LIMITS.writes - ONE_PLAN_RUNS - ONE_PLAN_JOBS - 1,
```

## Red

```
     × fits that room to the caps: a run and a wait per import, three jobs with a wait each, two more steps 4ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
 FAIL  src/assistant/tools/guidance-one-plan.test.ts > the one-plan guidance > fits that room to the caps: a run and a wait per import, three jobs with a wait each, two more steps
AssertionError: expected 7 to be 6 // Object.is equality
- Expected
+ Received
- 6
+ 7
 ❯ src/assistant/tools/guidance-one-plan.test.ts:43:31
```

The failure is the test's own expectation, shown above.

## Green

After `guidance.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/tools/guidance-one-plan.test.ts > the one-plan guidance > fits that room to the caps: a run and a wait per import, three jobs with a wait each, two more steps 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/assistant/tools/guidance-one-plan.test.ts > the one-plan guidance > fits that room to the caps: a run and a wait per import, three jobs with a wait each, two more steps 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/assistant/tools/guidance-one-plan.test.ts > the one-plan guidance > fits that room to the caps: a run and a wait per import, three jobs with a wait each, two more steps 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **Tests the item.** Fits that room to the caps: a run and a wait per import, three jobs with a wait each, two more steps.
- **Real path.** The real validators (`shared/plan_schema.py`, `plan/validate.ts`), the plan catalogue and the guidance builder; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the one-plan guidance names one more import than the caps leave), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
