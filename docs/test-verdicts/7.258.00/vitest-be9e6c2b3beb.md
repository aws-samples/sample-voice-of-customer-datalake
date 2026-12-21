---
item: 7.258.00
test: voc-datalake/lambda/stream/src/plan-step/deployment-shared.test.ts::a plan's automation create from a workspace that still shares the deployment's data > after the flip (the workspace no longer shares) the create goes on
digest: 22a74ccbf941fd0bf5767ea7780832ca1a206ba174f84e546f3ca777ed0b9a7e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 956c28fc7da744168f48f4d877bf66b90526081d
tree: 8e1f81c183e76440024dc8e7201293b674185a81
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/plan-step/deployment-shared.test.ts -t '^a plan'"'"'s automation create from a workspace that still shares the deployment'"'"'s data > after the flip \(the workspace no longer shares\) the create goes on$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at c1234825a, the carry's base.

## Break

The flip is ignored: a workspace other than default still shares once the stores are split. (Refitted at train 55 to the code as slice D and its fix left it: the same break of the same rule; the `!resolved &&` guard of slugSharesDeployment is now the line `if (resolved) return false;` in sharedRefused; removing it ignores the flip, so a workspace other than default still shares once the stores are split.)

```diff
--- a/voc-datalake/lambda/stream/src/assistant/session/workspace-sharing.ts
+++ b/voc-datalake/lambda/stream/src/assistant/session/workspace-sharing.ts
@@ -89,2 +89,1 @@
-  resolved: boolean = DEPLOYMENT_RESOLVED, projects: boolean = PROJECTS_RESOLVED): boolean {
-  if (resolved) return false;
+  resolved: boolean = DEPLOYMENT_RESOLVED, projects: boolean = PROJECTS_RESOLVED): boolean {
```

## Red

```
 ❯ src/plan-step/deployment-shared.test.ts (24 tests | 1 failed | 23 skipped) 16ms
   ❯ a plan's automation create from a workspace that still shares the deployment's data (15)
     × after the flip (the workspace no longer shares) the create goes on 14ms
 Test Files  1 failed (1)
      Tests  1 failed | 23 skipped (24)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/plan-step/deployment-shared.test.ts > a plan's automation create from a workspace that still shares the deployment's data > after the flip (the workspace no longer shares) the create goes on
AssertionError: expected { …(3) } to match object { …(3) }
- Expected
+ Received
-     "fingerprint": "504a920a5a1a886470a9777cf03d6c916c11c15a3ccf6eb9e6c0cbb064aca401",
-     "status": "done",
+     "status": "failed",
-   "routes": [
-     "POST /agents",
-   ],
+   "routes": [],
 ❯ src/plan-step/deployment-shared.test.ts:121:8
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/plan-step/deployment-shared.test.ts > a plan's automation create from a workspace that still shares the deployment's data > after the flip (the workspace no longer shares) the create goes on 11ms
 Test Files  1 passed (1)
      Tests  1 passed | 23 skipped (24)
```

```
 ✓ src/plan-step/deployment-shared.test.ts > a plan's automation create from a workspace that still shares the deployment's data > after the flip (the workspace no longer shares) the create goes on 10ms
 Test Files  1 passed (1)
      Tests  1 passed | 23 skipped (24)
```

```
 ✓ src/plan-step/deployment-shared.test.ts > a plan's automation create from a workspace that still shares the deployment's data > after the flip (the workspace no longer shares) the create goes on 11ms
 Test Files  1 passed (1)
      Tests  1 passed | 23 skipped (24)
```

## Reasons

- **Tests the item.** After the flip (the workspace no longer shares) the create goes on.
- **Real path.** The real plan step (`plan-step/deployment-shared.ts`, `write-step.ts`) through runPlanStep and the real sharing read, the CDK stack synthesised, and the server's constants; nothing of the refusal under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the flip is ignored: a workspace other than default still shares once the stores are split), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Re-recorded** by voc-eval2/1 at b9d92a780 as 7.258.00, taken for voc-eval/220 (voc-lead's 12:11, which gave voc-eval2 7.574.00's moved entries): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 8e1f81c1 at 956c28fc7da744168f48f4d877bf66b90526081d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
