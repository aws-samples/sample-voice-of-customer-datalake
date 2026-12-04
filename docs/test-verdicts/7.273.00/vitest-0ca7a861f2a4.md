---
item: 7.273.00
test: voc-datalake/lambda/stream/src/assistant/tools/server/plan-slips.test.ts::the catalogue and plan guidance slips of 7.269.00 > (6) writes the routing lookups as plan_lookup calls, never a bare tool name
digest: ad69bbdce9a8ac249c8bbbf27ce3244f0b95440131a92ffd03b75888a97e25c8
verdict: ACCEPT
evaluator: voc-eval/191
author: voc-mp-c/author
sha: da712ce10
tree: bfe5df6dcd81114f8175da00e486367d91dc5cb4
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The system prompt tells the model to say a read the service failed, quoting it, even when the work goes on; the plan catalogue writes each write's step with its pack and kind, lists no card-only write and shows one complete import with its source_run wait; the guidance titles each import for its kind of source and writes the routing lookups as plan_lookup calls; the eval runner reads an approved plan's answer the same way whether a case lists it or not.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/server/plan-slips.test.ts -t '^the catalogue and plan guidance slips of 7\.269\.00 > \(6\) writes the routing lookups as plan_lookup calls, never a bare tool name$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at da712ce10, the carry's base.

## Break

The routing lookups are written as bare tool names, not plan_lookup calls.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts b/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts
@@ -85,7 +85,7 @@
     + `the ${ONE_PLAN_CONNECTORS} the user ranks first and say the others can be added once this plan is done. The plan `
     + 'has no PRD (the methodology\u2019s step between the PR/FAQ and the prototype): say so when you propose it and '
     + 'offer one afterwards. Never split such a request into several plans or approval cards.',
-  '- Route that request to an agent when one fits: before proposing the plan, plan_lookup {tool: "list_agents", args: {}}, '
+  '- Route that request to an agent when one fits: before proposing the plan, plan_lookup list_agents, '
     + 'plan_lookup {tool: "get_workflow", args: {workflow_id: <its workflow_id>}} and plan_lookup {tool: "get_metrics", args: '
     + `{metric: "sources", days: ${AGENT_REVIEW_DAYS}}}. An agent fits when ALL hold: the user `
     + 'is an administrator (run_agent is theirs); its workflow is Reviews \u2192 Prototype (steps aggregate_reviews, '
```

## Red

```
     × (6) writes the routing lookups as plan_lookup calls, never a bare tool name 5ms
 Test Files  1 failed (1)
      Tests  1 failed | 3 skipped (4)
 FAIL  src/assistant/tools/server/plan-slips.test.ts > the catalogue and plan guidance slips of 7.269.00 > (6) writes the routing lookups as plan_lookup calls, never a bare tool name
AssertionError: expected { call: false, bare: true } to strictly equal { call: true, bare: false }
- Expected
+ Received
-   "bare": false,
-   "call": true,
+   "bare": true,
+   "call": false,
 ❯ src/assistant/tools/server/plan-slips.test.ts:48:8
```

The failure is the test's own expectation, shown above.

## Green

After `guidance.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/tools/server/plan-slips.test.ts > the catalogue and plan guidance slips of 7.269.00 > (6) writes the routing lookups as plan_lookup calls, never a bare tool name 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/assistant/tools/server/plan-slips.test.ts > the catalogue and plan guidance slips of 7.269.00 > (6) writes the routing lookups as plan_lookup calls, never a bare tool name 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/assistant/tools/server/plan-slips.test.ts > the catalogue and plan guidance slips of 7.269.00 > (6) writes the routing lookups as plan_lookup calls, never a bare tool name 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

## Reasons

- **Tests the item.** (6) writes the routing lookups as plan_lookup calls, never a bare tool name.
- **Real path.** The real system prompt builder, plan catalogue (`tools/server/plan.ts`) and plan validator, tool guidance and the eval runner over the suite's fake model and account; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the routing lookups are written as bare tool names, not plan_lookup calls), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
