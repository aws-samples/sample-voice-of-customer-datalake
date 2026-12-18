---
item: 7.258.00
test: voc-datalake/lambda/stream/src/plan-step/deployment-shared.test.ts::a plan's automation create from a workspace that still shares the deployment's data > duplicate_workflow from a workspace other than default before the flip: refused, final, nothing sent
digest: b348267fb5eb8dc0651b0f24e821970d58ed8d1598dd003f0964786a4d340267
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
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
 ❯ src/plan-step/deployment-shared.test.ts (24 tests | 1 failed | 23 skipped) 13ms
   ❯ a plan's automation create from a workspace that still shares the deployment's data (15)
     × duplicate_workflow from a workspace other than default before the flip: refused, final, nothing sent 12ms
 Test Files  1 failed (1)
      Tests  1 failed | 23 skipped (24)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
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
 ❯ src/plan-step/deployment-shared.test.ts:109:70
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/plan-step/deployment-shared.test.ts > a plan's automation create from a workspace that still shares the deployment's data > duplicate_workflow from a workspace other than default before the flip: refused, final, nothing sent 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 23 skipped (24)
```

```
 ✓ src/plan-step/deployment-shared.test.ts > a plan's automation create from a workspace that still shares the deployment's data > duplicate_workflow from a workspace other than default before the flip: refused, final, nothing sent 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 23 skipped (24)
```

```
 ✓ src/plan-step/deployment-shared.test.ts > a plan's automation create from a workspace that still shares the deployment's data > duplicate_workflow from a workspace other than default before the flip: refused, final, nothing sent 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 23 skipped (24)
```

## Reasons

- **Tests the item.** Duplicate_workflow from a workspace other than default before the flip: refused, final, nothing sent.
- **Real path.** The real plan step (`plan-step/deployment-shared.ts`, `write-step.ts`) through runPlanStep and the real sharing read, the CDK stack synthesised, and the server's constants; nothing of the refusal under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a plan's duplicate_workflow is not refused), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Re-recorded** by voc-eval2/1 at b9d92a780 as 7.258.00, taken for voc-eval/220 (voc-lead's 12:11, which gave voc-eval2 7.574.00's moved entries): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
