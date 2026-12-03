---
item: 7.251.00
test: voc-datalake/lambda/stream/src/assistant/plan/validate.test.ts::validatePlan details > reports the jobs cap after the step-kind counts, as the Python mirror does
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/plan/validate.test.ts -t '^validatePlan details > reports the jobs cap after the step-kind counts, as the Python mirror does$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 5341ee683, the carry's base.

## Break

The jobs cap is reported before the step-kind counts.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/plan/validate.ts b/voc-datalake/lambda/stream/src/assistant/plan/validate.ts
--- a/voc-datalake/lambda/stream/src/assistant/plan/validate.ts
+++ b/voc-datalake/lambda/stream/src/assistant/plan/validate.ts
@@ -102,9 +102,9 @@
   const count = (kind: PlanStep['kind']) => plan.steps.filter((step) => step.kind === kind).length;
   const limits = [['write', PLAN_LIMITS.writes], ['wait', PLAN_LIMITS.waits], ['think', PLAN_LIMITS.thinks]] as const;
   const over: Errors = [
+    ...jobLimitErrors(plan),
     ...limits.filter(([kind, max]) => count(kind) > max)
       .map(([kind, max]) => ({ field: 'steps', message: `at most ${max} ${kind} steps` })),
-    ...jobLimitErrors(plan),
   ];
   const size = jsonSize(plan);
   if (size === undefined) return [...over, { message: 'the plan contains text that is not valid Unicode' }];
```

## Red

```
     × reports the jobs cap after the step-kind counts, as the Python mirror does 9ms
 Test Files  1 failed (1)
      Tests  1 failed | 80 skipped (81)
 FAIL  src/assistant/plan/validate.test.ts > validatePlan details > reports the jobs cap after the step-kind counts, as the Python mirror does
AssertionError: expected [ …(2) ] to strictly equal [ 'at most 12 write steps', …(1) ]
- Expected
+ Received
-   "at most 12 write steps",
+   "at most 12 write steps",
 ❯ src/assistant/plan/validate.test.ts:98:8
```

The failure is the test's own expectation, shown above.

## Green

After `validate.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/plan/validate.test.ts > validatePlan details > reports the jobs cap after the step-kind counts, as the Python mirror does 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 80 skipped (81)
```

```
 ✓ src/assistant/plan/validate.test.ts > validatePlan details > reports the jobs cap after the step-kind counts, as the Python mirror does 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 80 skipped (81)
```

```
 ✓ src/assistant/plan/validate.test.ts > validatePlan details > reports the jobs cap after the step-kind counts, as the Python mirror does 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 80 skipped (81)
```

## Reasons

- **Tests the item.** Reports the jobs cap after the step-kind counts, as the Python mirror does.
- **Real path.** The real validators (`shared/plan_schema.py`, `plan/validate.ts`), the plan catalogue and the guidance builder; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the jobs cap is reported before the step-kind counts), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
