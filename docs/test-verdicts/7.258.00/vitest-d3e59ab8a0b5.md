---
item: 7.258.00
test: voc-datalake/lambda/stream/src/plan-step/deployment-shared-slug.test.ts::a plan's automation create from a workspace whose META has no slug > a workspace whose META has no slug is refused as one that shares (never read as default), nothing sent
digest: 270cc9618609270222a04f96d28118d79e12860997e9b97cd086fb60c4e4a4a4
verdict: ACCEPT
evaluator: voc-eval/187
author: voc-mp-d/author
sha: f1af504ab
tree: 4ae161e0a77cc96d290e0cc6abaebb783a108cf8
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/plan-step/deployment-shared-slug.test.ts -t '^a plan'"'"'s automation create from a workspace whose META has no slug > a workspace whose META has no slug is refused as one that shares \(never read as default\), nothing sent$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at c1234825a, the carry's base.

## Break

A workspace whose META has no slug is read as the default one.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/session/workspace-sharing.ts b/voc-datalake/lambda/stream/src/assistant/session/workspace-sharing.ts
--- a/voc-datalake/lambda/stream/src/assistant/session/workspace-sharing.ts
+++ b/voc-datalake/lambda/stream/src/assistant/session/workspace-sharing.ts
@@ -37,7 +37,7 @@
 /** The server's rule over a workspace's slug (`resolved`: the flip, {@link DEPLOYMENT_RESOLVED}): a missing slug is
  *  not default, so it is refused (fail closed). */
 export function slugSharesDeployment(slug: unknown, resolved: boolean = DEPLOYMENT_RESOLVED): boolean {
-  return !resolved && slug !== DEFAULT_WORKSPACE_SLUG;
+  return !resolved && slug !== undefined && slug !== DEFAULT_WORKSPACE_SLUG;
 }
 
 /** The sharing read over voc-workspaces (`resolved`: the flip, for the tests; the deployment's constant otherwise). */
```

## Red

```
     × a workspace whose META has no slug is refused as one that shares (never read as default), nothing sent 13ms
 Test Files  1 failed (1)
      Tests  1 failed (1)
 FAIL  src/plan-step/deployment-shared-slug.test.ts > a plan's automation create from a workspace whose META has no slug > a workspace whose META has no slug is refused as one that shares (never read as default), nothing sent
AssertionError: expected { …(2) } to strictly equal { …(2) }
- Expected
+ Received
-   "calls": [],
+   "calls": [
+     {
+       "body": {
+         "name": "Checkout watcher",
+         "scope": {
+           "all": false,
+           "categories": [
+             "checkout",
+           ],
+           "subcategories": [],
+         },
+       },
+       "fn": "agents",
+       "method": "POST",
+       "path": "/agents",
+       "resource": "/agents",
+     },
+   ],
-     "error": "Projects, people and agents are shared across the deployment until workspaces are switched on: do this outside a workspace or in the default workspace.",
-     "final": true,
+     "fingerprint": "504a920a5a1a886470a9777cf03d6c916c11c15a3ccf6eb9e6c0cbb064aca401",
-     "status": "failed",
+     "outputs": {
+       "agent_id": "ag_1",
+     },
+     "status": "done",
 ❯ src/plan-step/deployment-shared-slug.test.ts:39:31
```

The failure is the test's own expectation, shown above.

## Green

After `workspace-sharing.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/plan-step/deployment-shared-slug.test.ts > a plan's automation create from a workspace whose META has no slug > a workspace whose META has no slug is refused as one that shares (never read as default), nothing sent 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 0 skipped (1)
```

```
 ✓ src/plan-step/deployment-shared-slug.test.ts > a plan's automation create from a workspace whose META has no slug > a workspace whose META has no slug is refused as one that shares (never read as default), nothing sent 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 0 skipped (1)
```

```
 ✓ src/plan-step/deployment-shared-slug.test.ts > a plan's automation create from a workspace whose META has no slug > a workspace whose META has no slug is refused as one that shares (never read as default), nothing sent 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 0 skipped (1)
```

## Reasons

- **Tests the item.** A workspace whose META has no slug is refused as one that shares (never read as default), nothing sent.
- **Real path.** The real plan step (`plan-step/deployment-shared.ts`) through runPlanStep and the real sharing read, and the CDK stack synthesised; nothing of the refusal under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a workspace whose META has no slug is read as the default one), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
