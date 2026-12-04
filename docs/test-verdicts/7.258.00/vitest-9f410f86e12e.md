---
item: 7.258.00
test: voc-datalake/lambda/stream/src/plan-step/deployment-shared.test.ts::a plan's automation create from a workspace that still shares the deployment's data > a workspace the approver may not enter is refused as not found, nothing read of it or sent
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/plan-step/deployment-shared.test.ts -t '^a plan'"'"'s automation create from a workspace that still shares the deployment'"'"'s data > a workspace the approver may not enter is refused as not found, nothing read of it or sent$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at c1234825a, the carry's base.

## Break

A workspace the approver may not enter is not refused.

```diff
diff --git a/voc-datalake/lambda/stream/src/plan-step/deployment-shared.ts b/voc-datalake/lambda/stream/src/plan-step/deployment-shared.ts
--- a/voc-datalake/lambda/stream/src/plan-step/deployment-shared.ts
+++ b/voc-datalake/lambda/stream/src/plan-step/deployment-shared.ts
@@ -48,7 +48,7 @@
   if (!DEPLOYMENT_AUTOMATION_CREATES.has(tool)) return undefined;
   const scope = await verifyReadScope(deps.membership, claims);
   if (scope.kind === 'deployment') return undefined;
-  if (scope.kind === 'refused') return WORKSPACE_NOT_FOUND;
+  if (scope.kind === 'refused') return undefined;
   // Defensive: handler.ts builds the membership and the sharing read together, from WORKSPACES_TABLE, or neither.
   if (deps.sharing === undefined) return SHARED_UNTIL_SWITCHED;
   return await deps.sharing.sharesDeployment(scope.workspace) ? SHARED_UNTIL_SWITCHED : undefined;
```

## Red

```
     × a workspace the approver may not enter is refused as not found, nothing read of it or sent 14ms
 Test Files  1 failed (1)
      Tests  1 failed | 22 skipped (23)
 FAIL  src/plan-step/deployment-shared.test.ts > a plan's automation create from a workspace that still shares the deployment's data > a workspace the approver may not enter is refused as not found, nothing read of it or sent
AssertionError: expected { status: 'done', …(3) } to strictly equal { status: 'failed', …(3) }
- Expected
+ Received
-   "error": "Workspace not found",
-   "final": true,
+   "fingerprint": "504a920a5a1a886470a9777cf03d6c916c11c15a3ccf6eb9e6c0cbb064aca401",
-   "status": "failed",
+   "outputs": {
+     "agent_id": "ag_1",
+   },
+   "status": "done",
 ❯ src/plan-step/deployment-shared.test.ts:122:8
```

The failure is the test's own expectation, shown above.

## Green

After `deployment-shared.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/plan-step/deployment-shared.test.ts > a plan's automation create from a workspace that still shares the deployment's data > a workspace the approver may not enter is refused as not found, nothing read of it or sent 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 22 skipped (23)
```

```
 ✓ src/plan-step/deployment-shared.test.ts > a plan's automation create from a workspace that still shares the deployment's data > a workspace the approver may not enter is refused as not found, nothing read of it or sent 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 22 skipped (23)
```

```
 ✓ src/plan-step/deployment-shared.test.ts > a plan's automation create from a workspace that still shares the deployment's data > a workspace the approver may not enter is refused as not found, nothing read of it or sent 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 22 skipped (23)
```

## Reasons

- **Tests the item.** A workspace the approver may not enter is refused as not found, nothing read of it or sent.
- **Real path.** The real plan step (`plan-step/deployment-shared.ts`) through runPlanStep and the real sharing read, and the CDK stack synthesised; nothing of the refusal under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a workspace the approver may not enter is not refused), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
