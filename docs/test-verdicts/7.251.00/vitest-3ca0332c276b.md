---
item: 7.251.00
test: voc-datalake/lambda/stream/src/assistant/plan/validate.test.ts::validatePlan details > fits the one-plan flow to the job and wait caps exactly, one import per kind of source
digest: 551639f3822f76f4de1841680c559c6e3d54045087912f7890683c0654958aac
verdict: ACCEPT
evaluator: voc-eval/163
author: voc-mp-e/author
sha: 5341ee683
tree: 1f9ae2d1680fd6bf5278ff53701b46763b97eb15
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/plan/validate.test.ts -t '^validatePlan details > fits the one-plan flow to the job and wait caps exactly, one import per kind of source$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 5341ee683, the carry's base.

## Break

A plan of exactly the jobs cap is refused.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/plan/validate.ts b/voc-datalake/lambda/stream/src/assistant/plan/validate.ts
--- a/voc-datalake/lambda/stream/src/assistant/plan/validate.ts
+++ b/voc-datalake/lambda/stream/src/assistant/plan/validate.ts
@@ -93,7 +93,7 @@
 /** More write steps that start a background job than PLAN_LIMITS.jobs: the conductor would stop the plan at the next start. */
 function jobLimitErrors(plan: VocPlan): Errors {
   const jobs = plan.steps.filter((step) => step.kind === 'write' && JOB_TOOL_SET.has(step.write.tool)).length;
-  return jobs > PLAN_LIMITS.jobs
+  return jobs >= PLAN_LIMITS.jobs
     ? [{ field: 'steps', message: `at most ${PLAN_LIMITS.jobs} steps that start a background job (${JOB_TOOLS.join(', ')})` }]
     : [];
 }
```

## Red

```
     × fits the one-plan flow to the job and wait caps exactly, one import per kind of source 9ms
 Test Files  1 failed (1)
      Tests  1 failed | 80 skipped (81)
 FAIL  src/assistant/plan/validate.test.ts > validatePlan details > fits the one-plan flow to the job and wait caps exactly, one import per kind of source
AssertionError: expected [ +0, +0 ] to strictly equal [ 6, 6 ]
- Expected
+ Received
-   6,
-   6,
+   0,
+   0,
 ❯ src/assistant/plan/validate.test.ts:106:80
```

The failure is the test's own expectation, shown above.

## Green

After `validate.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/plan/validate.test.ts > validatePlan details > fits the one-plan flow to the job and wait caps exactly, one import per kind of source 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 80 skipped (81)
```

```
 ✓ src/assistant/plan/validate.test.ts > validatePlan details > fits the one-plan flow to the job and wait caps exactly, one import per kind of source 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 80 skipped (81)
```

```
 ✓ src/assistant/plan/validate.test.ts > validatePlan details > fits the one-plan flow to the job and wait caps exactly, one import per kind of source 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 80 skipped (81)
```

## Reasons

- **Tests the item.** Fits the one-plan flow to the job and wait caps exactly, one import per kind of source.
- **Real path.** The real validators (`shared/plan_schema.py`, `plan/validate.ts`), the plan catalogue and the guidance builder; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a plan of exactly the jobs cap is refused), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
