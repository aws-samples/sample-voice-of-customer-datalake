---
item: 7.251.00
test: voc-datalake/lambda/stream/src/assistant/tools/server/plan.test.ts::plan_catalogue > tells the planner the jobs cap and which writes count toward it
digest: 3017194160931f8257c13e8f35d6b3473fb4c3a2b51771f19991dd466f7da7cd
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/server/plan.test.ts -t '^plan_catalogue > tells the planner the jobs cap and which writes count toward it$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 5341ee683, the carry's base.

## Break

The plan catalogue does not tell the planner the jobs cap.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts b/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts
@@ -79,7 +79,6 @@
     + 'every one shown to the user and approved as written); it produces choice, feature_idea, custom_instructions, reason, '
     + 'and {{sN.feature_idea}} may fill only generate_document.feature_idea, {{sN.custom_instructions}} only '
     + 'generate_personas.custom_instructions (the picked candidate\u2019s own text, never the model\u2019s).',
-  `At most ${PLAN_LIMITS.jobs} write steps that start a background job (${JOB_TOOLS.join(', ')}): a plan with more is refused.`,
   `At most ${PLAN_LIMITS.steps} steps. Arg values: literals (shown to the user and approved as-is), "{{s2.project_id}}" `
     + '(an output of a step this one runs after), or "{{free}}" (only on a free: field; written at run time).',
   'Outputs a write produces: project_id, job_id, execution_id, app_config_id, source_platform (create_app_connector: the source '
```

## Red

```
     × tells the planner the jobs cap and which writes count toward it 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 15 skipped (16)
 FAIL  src/assistant/tools/server/plan.test.ts > plan_catalogue > tells the planner the jobs cap and which writes count toward it
AssertionError: expected [ …(117) ] to include 'At most 6 write steps that start a ba…'
 ❯ src/assistant/tools/server/plan.test.ts:23:32
```

The failure is the test's own expectation, shown above.

## Green

After `plan.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/tools/server/plan.test.ts > plan_catalogue > tells the planner the jobs cap and which writes count toward it 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/assistant/tools/server/plan.test.ts > plan_catalogue > tells the planner the jobs cap and which writes count toward it 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/assistant/tools/server/plan.test.ts > plan_catalogue > tells the planner the jobs cap and which writes count toward it 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

## Reasons

- **Tests the item.** Tells the planner the jobs cap and which writes count toward it.
- **Real path.** The real validators (`shared/plan_schema.py`, `plan/validate.ts`), the plan catalogue and the guidance builder; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the plan catalogue does not tell the planner the jobs cap), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
