---
item: 7.251.00
test: voc-datalake/lambda/stream/src/assistant/tools/guidance-one-plan.test.ts::the one-plan guidance > says the plan leaves out the PRD and offers it afterwards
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/guidance-one-plan.test.ts -t '^the one-plan guidance > says the plan leaves out the PRD and offers it afterwards$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 5341ee683, the carry's base.

## Break

The guidance does not say the plan leaves out the PRD.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts b/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts
@@ -83,8 +83,7 @@
     + `(${PLAN_LIMITS.jobs} jobs, ${PLAN_LIMITS.waits} waits, ${PLAN_LIMITS.writes} writes, ${PLAN_LIMITS.steps} steps) `
     + `leave room for ${ONE_PLAN_RUNS} imports and ${ONE_PLAN_CONNECTORS} connectors: with more apps or pages, propose `
     + `the ${ONE_PLAN_CONNECTORS} the user ranks first and say the others can be added once this plan is done. The plan `
-    + 'has no PRD (the methodology\u2019s step between the PR/FAQ and the prototype): say so when you propose it and '
-    + 'offer one afterwards. Never split such a request into several plans or approval cards.',
+    + 'Never split such a request into several plans or approval cards.',
   '- Route that request to an agent when one fits: before proposing the plan, plan_lookup {tool: "list_agents", args: {}}, '
     + 'plan_lookup {tool: "get_workflow", args: {workflow_id: <its workflow_id>}} and plan_lookup {tool: "get_metrics", args: '
     + `{metric: "sources", days: ${AGENT_REVIEW_DAYS}}}. An agent fits when ALL hold: the user `
```

## Red

```
     × says the plan leaves out the PRD and offers it afterwards 5ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
 FAIL  src/assistant/tools/guidance-one-plan.test.ts > the one-plan guidance > says the plan leaves out the PRD and offers it afterwards
AssertionError: expected '- Import, analyse and build in ONE pl…' to contain 'The plan has no PRD'
Expected: "The plan has no PRD"
Received: "- Import, analyse and build in ONE plan, one approval (e.g. "import <company>’s reviews, find the top issue and make a project with personas, a PR/FAQ and a prototype for it"): a create_app_connector step for each app or review page, producing source_platform; then for each kind of source (app_reviews_ios, app_reviews_android, web_reviews) ONE run_source {source: <kind>} after all its connectors, which imports every configured app or page of that kind: title it for its kind (app_reviews_ios "Import every configured App Store app", app_reviews_android "Import every configured Google Play app", web_reviews "Import every configured review page") and say so, then a source_run wait on its execution_id; then ONE insights think step after every wait, with choose_from: the candidate issues you write out (2-8, each a feature_idea and a custom_instructions naming the company), its brief telling it to read each new source with list_feedback {source} (the stored names, e.g. "ExampleAir_iOS", "web_trustpilot_example_air") and to quote the reviews it counts; then create_project, generate_personas (custom_instructions "{{sN.custom_instructions}}", sources the connectors’ {{sN.source_platform}}), generate_document prfaq (feature_idea "{{sN.feature_idea}}", the same sources) and build_prototype, each job followed by its project_job wait. The caps (6 jobs, 6 waits, 12 writes, 20 steps) leave room for 3 imports and 5 connectors: with more apps or pages, propose the 5 the user ranks first and say the others can be added once this plan is done. The plan Never split such a request into several plans or approval cards."
 ❯ src/assistant/tools/guidance-one-plan.test.ts:47:21
```

The failure is the test's own expectation, shown above.

## Green

After `guidance.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/tools/guidance-one-plan.test.ts > the one-plan guidance > says the plan leaves out the PRD and offers it afterwards 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/assistant/tools/guidance-one-plan.test.ts > the one-plan guidance > says the plan leaves out the PRD and offers it afterwards 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/assistant/tools/guidance-one-plan.test.ts > the one-plan guidance > says the plan leaves out the PRD and offers it afterwards 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **Tests the item.** Says the plan leaves out the PRD and offers it afterwards.
- **Real path.** The real validators (`shared/plan_schema.py`, `plan/validate.ts`), the plan catalogue and the guidance builder; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the guidance does not say the plan leaves out the PRD), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
