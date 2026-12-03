---
item: 7.258.00
test: voc-datalake/lambda/stream/src/plan-step/deployment-shared-slug.test.ts::a plan's automation create from a workspace whose META has no slug > a workspace whose META has no slug is refused as one that shares (never read as default), nothing sent
digest: edaaf272fbf4546689bbaef736a6421bb3f998c998faac8beec9cfce612a25be
verdict: ACCEPT
evaluator: voc-eval/177
author: voc-mp-d/author
sha: afecde9ef
tree: f7e97a505745dfb45bbfcd2b60ff449cd15df39e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A plan step's automation create from a workspace other than default before the flip fails closed: a workspace the approver may not enter is refused as not found, a membership with no sharing read is refused, and a workspace whose META has no slug is refused as one that shares, each with nothing sent.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/plan-step/deployment-shared-slug.test.ts -t '^a plan'"'"'s automation create from a workspace whose META has no slug > a workspace whose META has no slug is refused as one that shares \(never read as default\), nothing sent$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at afecde9ef, the carry's base.

## Break

The slug is not read (a missing slug read as default).

```diff
diff --git a/voc-datalake/lambda/stream/src/plan-step/deployment-shared.ts b/voc-datalake/lambda/stream/src/plan-step/deployment-shared.ts
--- a/voc-datalake/lambda/stream/src/plan-step/deployment-shared.ts
+++ b/voc-datalake/lambda/stream/src/plan-step/deployment-shared.ts
@@ -64,7 +64,7 @@
   return {
     async sharesDeployment(workspace) {
       const meta = await readWorkspaceRow(client, tableName, { pk: `WS#${workspace}`, sk: 'META' }, SLUG_READ_ATTRIBUTES);
-      return slugSharesDeployment(meta.slug, resolved);
+      return slugSharesDeployment(meta.slug ?? 'default', resolved);
     },
   };
 }
```

## Red

```
     × a workspace whose META has no slug is refused as one that shares (never read as default), nothing sent 14ms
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

After `deployment-shared.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/plan-step/deployment-shared-slug.test.ts > a plan's automation create from a workspace whose META has no slug > a workspace whose META has no slug is refused as one that shares (never read as default), nothing sent 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 0 skipped (1)
```

```
 ✓ src/plan-step/deployment-shared-slug.test.ts > a plan's automation create from a workspace whose META has no slug > a workspace whose META has no slug is refused as one that shares (never read as default), nothing sent 9ms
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
- **Fails on the break.** With the break (the slug is not read (a missing slug read as default)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
