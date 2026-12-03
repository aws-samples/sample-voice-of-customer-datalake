---
item: 7.258.00
test: voc-datalake/lambda/stream/src/plan-step/deployment-shared.test.ts::a plan's automation create from a workspace that still shares the deployment's data > duplicate_workflow from a workspace other than default before the flip: refused, final, nothing sent
digest: cd153b31b28fa0b377cfc7a10ed704165defe7ee6152f21fa0da130214b298b4
verdict: ACCEPT
evaluator: voc-eval/172
author: voc-mp-d/author
sha: c1234825a
tree: 6d907a1fd7844e49b523e4f90fe32a0720aeb851
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A plan approved in a workspace that still shares the deployment's data no longer creates the deployment's agent or flow: its create_agent, create_workflow and duplicate_workflow steps fail for good with the server's sentence, nothing sent; in the default workspace, outside one and after the flip they go on; the copy's flip is the server's; voc-plan-step may read a workspace's META only as pk, sk and slug.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/plan-step/deployment-shared.test.ts -t '^a plan'"'"'s automation create from a workspace that still shares the deployment'"'"'s data > duplicate_workflow from a workspace other than default before the flip: refused, final, nothing sent$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at c1234825a, the carry's base.

## Break

A plan's duplicate_workflow is not refused.

```diff
diff --git a/voc-datalake/lambda/stream/src/plan-step/deployment-shared.ts b/voc-datalake/lambda/stream/src/plan-step/deployment-shared.ts
--- a/voc-datalake/lambda/stream/src/plan-step/deployment-shared.ts
+++ b/voc-datalake/lambda/stream/src/plan-step/deployment-shared.ts
@@ -40,7 +40,7 @@
 /** The plan writes that create an automation the deployment owns (the agents API, called without a workspace): an
  *  agent, a flow, and a flow's copy (`POST /workflows/{id}/duplicate`, a new flow). The writes that change one
  *  already there (update, enable, run, cancel) are not creates, as in the web app. */
-const DEPLOYMENT_AUTOMATION_CREATES: ReadonlySet<string> = new Set(['create_agent', 'create_workflow', 'duplicate_workflow']);
+const DEPLOYMENT_AUTOMATION_CREATES: ReadonlySet<string> = new Set(['create_agent', 'create_workflow']);
 
 /** What the slug read names: a subset of lambda/shared/workspace.py `META_READ_ATTRIBUTES`, and exactly the grant's
  *  (lib/utils/workspace-resolution-grants.ts `PLAN_STEP_SLUG_ATTRIBUTES`, LOCKSTEP). A read of its own, not merged
```

## Red

```
     × duplicate_workflow from a workspace other than default before the flip: refused, final, nothing sent 14ms
 Test Files  1 failed (1)
      Tests  1 failed | 22 skipped (23)
 FAIL  src/plan-step/deployment-shared.test.ts > a plan's automation create from a workspace that still shares the deployment's data > duplicate_workflow from a workspace other than default before the flip: refused, final, nothing sent
AssertionError: expected { …(3) } to strictly equal { …(3) }
- Expected
+ Received
-   "asked": [
-     "ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8",
-   ],
+   "asked": [],
-     "error": "Projects, people and agents are shared across the deployment until workspaces are switched on: do this outside a workspace or in the default workspace.",
-     "final": true,
+     "fingerprint": "a4c0447e5217891aee7b6585bf1bd90ad8a0751ef1ca8e9edd4f516d03a861a4",
-     "status": "failed",
+     "outputs": {
+       "workflow_id": "wf_2",
+     },
+     "status": "done",
-   "routes": [],
+   "routes": [
+     "POST /workflows/wf_default/duplicate",
+   ],
 ❯ src/plan-step/deployment-shared.test.ts:105:70
```

The failure is the test's own expectation, shown above.

## Green

After `deployment-shared.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/plan-step/deployment-shared.test.ts > a plan's automation create from a workspace that still shares the deployment's data > duplicate_workflow from a workspace other than default before the flip: refused, final, nothing sent 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 22 skipped (23)
```

```
 ✓ src/plan-step/deployment-shared.test.ts > a plan's automation create from a workspace that still shares the deployment's data > duplicate_workflow from a workspace other than default before the flip: refused, final, nothing sent 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 22 skipped (23)
```

```
 ✓ src/plan-step/deployment-shared.test.ts > a plan's automation create from a workspace that still shares the deployment's data > duplicate_workflow from a workspace other than default before the flip: refused, final, nothing sent 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 22 skipped (23)
```

## Reasons

- **Tests the item.** Duplicate_workflow from a workspace other than default before the flip: refused, final, nothing sent.
- **Real path.** The real plan step (`plan-step/deployment-shared.ts`, `write-step.ts`) through runPlanStep and the real sharing read, the CDK stack synthesised, and the server's constants; nothing of the refusal under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a plan's duplicate_workflow is not refused), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
