---
item: 7.258.00
test: voc-datalake/lambda/stream/src/plan-step/deployment-shared.test.ts::a plan's automation create from a workspace that still shares the deployment's data > a membership with no sharing read is refused too (a defensive branch: production builds both or neither)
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/plan-step/deployment-shared.test.ts -t '^a plan'"'"'s automation create from a workspace that still shares the deployment'"'"'s data > a membership with no sharing read is refused too \(a defensive branch: production builds both or neither\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at c1234825a, the carry's base.

## Break

With no sharing read the create goes on (fails open).

```diff
diff --git a/voc-datalake/lambda/stream/src/plan-step/deployment-shared.ts b/voc-datalake/lambda/stream/src/plan-step/deployment-shared.ts
--- a/voc-datalake/lambda/stream/src/plan-step/deployment-shared.ts
+++ b/voc-datalake/lambda/stream/src/plan-step/deployment-shared.ts
@@ -50,6 +50,6 @@
   if (scope.kind === 'deployment') return undefined;
   if (scope.kind === 'refused') return WORKSPACE_NOT_FOUND;
   // Defensive: handler.ts builds the membership and the sharing read together, from WORKSPACES_TABLE, or neither.
-  if (deps.sharing === undefined) return SHARED_UNTIL_SWITCHED;
+  if (deps.sharing === undefined) return undefined;
   return await deps.sharing.sharesDeployment(scope.workspace) ? SHARED_UNTIL_SWITCHED : undefined;
 }
```

## Red

```
     × a membership with no sharing read is refused too (a defensive branch: production builds both or neither) 16ms
 Test Files  1 failed (1)
      Tests  1 failed | 22 skipped (23)
 FAIL  src/plan-step/deployment-shared.test.ts > a plan's automation create from a workspace that still shares the deployment's data > a membership with no sharing read is refused too (a defensive branch: production builds both or neither)
AssertionError: expected { status: 'done', …(3) } to match object { status: 'failed', …(2) }
- Expected
+ Received
-   "error": "Projects, people and agents are shared across the deployment until workspaces are switched on: do this outside a workspace or in the default workspace.",
-   "final": true,
-   "status": "failed",
+   "status": "done",
 ❯ src/plan-step/deployment-shared.test.ts:136:71
```

The failure is the test's own expectation, shown above.

## Green

After `deployment-shared.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/plan-step/deployment-shared.test.ts > a plan's automation create from a workspace that still shares the deployment's data > a membership with no sharing read is refused too (a defensive branch: production builds both or neither) 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 22 skipped (23)
```

```
 ✓ src/plan-step/deployment-shared.test.ts > a plan's automation create from a workspace that still shares the deployment's data > a membership with no sharing read is refused too (a defensive branch: production builds both or neither) 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 22 skipped (23)
```

```
 ✓ src/plan-step/deployment-shared.test.ts > a plan's automation create from a workspace that still shares the deployment's data > a membership with no sharing read is refused too (a defensive branch: production builds both or neither) 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 22 skipped (23)
```

## Reasons

- **Tests the item.** A membership with no sharing read is refused too (a defensive branch: production builds both or neither).
- **Real path.** The real plan step (`plan-step/deployment-shared.ts`) through runPlanStep and the real sharing read, and the CDK stack synthesised; nothing of the refusal under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (with no sharing read the create goes on (fails open)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
