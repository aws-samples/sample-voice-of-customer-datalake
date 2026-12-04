---
item: 7.258.00
test: voc-datalake/lambda/stream/src/plan-step/deployment-shared.test.ts::a plan's automation create from a workspace that still shares the deployment's data > duplicate_workflow from a workspace other than default before the flip: refused, final, nothing sent
digest: 72437fa7a1a9187504b94854b9de3bc8f9dd20fa65960e2da63e521df539f44f
verdict: ACCEPT
evaluator: voc-eval/220
author: voc-mp-d/author
sha: 2c21dbb4c
tree: 8aeb3bcae0bf64573166ed6c191eedf2101fe1ff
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
@@ -29,7 +29,7 @@
  *  agent, a flow, and a flow's copy (`POST /workflows/{id}/duplicate`, a new flow). The writes that change one
  *  already there (update, enable, run, cancel) are not creates, as in the web app. The chat refuses the same ones
  *  before their card (assistant/plan/workspace-plan-rules.ts `SHARED_PLAN_WRITES`, built from this set). */
-export const DEPLOYMENT_AUTOMATION_CREATES: ReadonlySet<string> = new Set(['create_agent', 'create_workflow', 'duplicate_workflow']);
+export const DEPLOYMENT_AUTOMATION_CREATES: ReadonlySet<string> = new Set(['create_agent', 'create_workflow']);
 
 /** What the refusal needs: the approver's membership (slice 1's check) and the sharing read; either absent fails
  *  closed for a named workspace. */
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
 ✓ src/plan-step/deployment-shared.test.ts > a plan's automation create from a workspace that still shares the deployment's data > duplicate_workflow from a workspace other than default before the flip: refused, final, nothing sent 9ms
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
