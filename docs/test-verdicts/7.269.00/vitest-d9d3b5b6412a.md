---
item: 7.269.00
test: voc-datalake/lambda/stream/src/assistant/tools/server/plan-calls.test.ts::plan_catalogue writes each line as the call it is > shows one complete choosing plan that the plan validator accepts as written
digest: aecf046403c778ab7ab53bb9c8ce27c1789a730f6302c9ba5ff953bdd2d1ee74
verdict: ACCEPT
evaluator: voc-eval/190
author: voc-mp-c/author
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

plan_catalogue writes each tool's line as the call that reaches it (a read as its plan_lookup call, a write as the plan step that names it), says once above the list that a read is reached only through plan_lookup, and shows one complete choosing plan the validator accepts; the eval's errors_quoted leaves out a refused plan draft a later accepted propose_plan replaced (not the workspace's refusal of an agent run), a running claim about the plan is grounded by the plan the person approved before it, and the Android cases give the package or ask for it first (package_asked_first).

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/server/plan-calls.test.ts -t '^plan_catalogue writes each line as the call it is > shows one complete choosing plan that the plan validator accepts as written$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 73ae01869, the carry's base.

## Break

The example's choosing step does not produce feature_idea.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts b/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts
@@ -107,7 +107,7 @@
       think: { brief: 'Read the Example Air iOS reviews and pick the candidate they support best, with counts.', choose_from: [
         { id: 'refunds', feature_idea: 'Faster refunds for Example Air customers whose flights are cancelled' },
         { id: 'tracking', feature_idea: 'Live baggage tracking for Example Air customers' },
-      ] }, produces: ['feature_idea', 'reason'] },
+      ] }, produces: ['reason'] },
     { id: 's3', pack: 'project', kind: 'write', after: ['s2'], title: 'Write the PR/FAQ', write: { tool: 'generate_document', args: {
       project_id: '{{s1.project_id}}', doc_type: 'prfaq', title: 'Example Air: the chosen feature', feature_idea: '{{s2.feature_idea}}',
       sources: ['ExampleAir_iOS'] } }, produces: ['job_id'] },
```

## Red

```
     × shows one complete choosing plan that the plan validator accepts as written 15ms
 Test Files  1 failed (1)
      Tests  1 failed | 3 skipped (4)
 FAIL  src/assistant/tools/server/plan-calls.test.ts > plan_catalogue writes each line as the call it is > shows one complete choosing plan that the plan validator accepts as written
AssertionError: expected { ok: false, choosing: false, …(1) } to strictly equal { ok: true, choosing: true, …(1) }
- Expected
+ Received
-   "choosing": true,
-   "filled": true,
-   "ok": true,
+   "choosing": false,
+   "filled": false,
+   "ok": false,
 ❯ src/assistant/tools/server/plan-calls.test.ts:54:8
```

The failure is the test's own expectation, shown above.

## Green

After `plan.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/tools/server/plan-calls.test.ts > plan_catalogue writes each line as the call it is > shows one complete choosing plan that the plan validator accepts as written 11ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/assistant/tools/server/plan-calls.test.ts > plan_catalogue writes each line as the call it is > shows one complete choosing plan that the plan validator accepts as written 12ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/assistant/tools/server/plan-calls.test.ts > plan_catalogue writes each line as the call it is > shows one complete choosing plan that the plan validator accepts as written 11ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

## Reasons

- **Tests the item.** Shows one complete choosing plan that the plan validator accepts as written.
- **Real path.** The real plan catalogue (`tools/server/plan.ts`) and plan validator, the eval rubric, case loader and cases over the tests' own transcripts; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the example's choosing step does not produce feature_idea), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
