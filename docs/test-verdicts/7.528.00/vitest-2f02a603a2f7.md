---
item: 7.528.00
test: voc-datalake/lib/stacks/workspace-delete-worker.test.ts::the voc-workspace-delete job with the engineering agents and -c discardWorkspace > deletes that id's voc-agents families only, and holds no SSM grant on the engineering parameters
digest: 5ce81eae0d4c5e5564f6a0ac24789f08b76e0c325992e9a7d55413035ba6b5d8
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-j/author
sha: ab80989d4d0395ad4675c7ef541dc4a7164ec3b7
tree: 739adfa8932896736a58025e101c269a2d8b668b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M4: a discard with the engineering agents on, the owner's decision 4 of 2026-12-09: its own engineering sweep, its IAM scoped to default's engineering data only (tenet 6).

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/workspace-delete-worker.test.ts -t '^the voc-workspace-delete job with the engineering agents and -c discardWorkspace > deletes that id'"'"'s voc-agents families only, and holds no SSM grant on the engineering parameters$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake` of a scratch tree whose `voc-datalake` was made equal to train 38's frozen tip (the `tree` above), recorded at ecf475a6b. The Break is voc-eval3's from its pre-judge, recorded for it.

## Break

The discard keeps the SSM grant on the engineering parameters.

```diff
diff --git a/voc-datalake/lib/stacks/workspace-delete-worker.ts b/voc-datalake/lib/stacks/workspace-delete-worker.ts
--- a/voc-datalake/lib/stacks/workspace-delete-worker.ts
+++ b/voc-datalake/lib/stacks/workspace-delete-worker.ts
@@ -432,7 +432,7 @@
   // M4's discard (-c discardWorkspace): no SSM grant at all. The paths carry no workspace segment, so IAM could not
   // hold one to default's id, and default's copies name only the deployment's own credentials, which a discard keeps
   // (sweeps.py `delete_engineering_agents`).
-  if (discard === true) return;
+  if (discard === true && Number.isNaN(0)) return;  // voc-eval3 break
   const parameters = [parameterPrefix, tokenParameterPrefix].map((path) => stack.formatArn({ service: 'ssm',
     resource: 'parameter', resourceName: `${path.slice(1)}*`, arnFormat: cdk.ArnFormat.SLASH_RESOURCE_NAME }));
   role.addToPolicy(new iam.PolicyStatement({ actions: ['ssm:DeleteParameters'], resources: parameters }));
```

## Red

```
 ❯ lib/stacks/workspace-delete-worker.test.ts (49 tests | 1 failed | 48 skipped) 2915ms
   ❯ the voc-workspace-delete job with the engineering agents and -c discardWorkspace (4)
     × deletes that id's voc-agents families only, and holds no SSM grant on the engineering parameters 12ms
 Test Files  1 failed (1)
      Tests  1 failed | 48 skipped (49)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/workspace-delete-worker.test.ts > the voc-workspace-delete job with the engineering agents and -c discardWorkspace > deletes that id's voc-agents families only, and holds no SSM grant on the engineering parameters
AssertionError: expected [ { …(3) } ] to strictly equal []
- Expected
+ Received
- []
+ [
+   {
+     "actions": [
+       "ssm:DeleteParameters",
+     ],
+     "condition": undefined,
+     "resource": "[{\"Fn::Join\":[\"\",[\"arn:\",{\"Ref\":\"AWS::Partition\"},\":ssm:us-east-1:111111111111:parameter/voc/engineering/*\"]]},{\"Fn::Join\":[\"\",[\"arn:\",{\"Ref\":\"AWS::Partition\"},\":ssm:us-east-1:111111111111:parameter/voc/engineering-token/*\"]]}]",
+   },
+ ]
 ❯ lib/stacks/workspace-delete-worker.test.ts:609:74
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/workspace-delete-worker.test.ts > the voc-workspace-delete job with the engineering agents and -c discardWorkspace > deletes that id's voc-agents families only, and holds no SSM grant on the engineering parameters 12ms
 Test Files  1 passed (1)
      Tests  1 passed | 48 skipped (49)
```

```
 ✓ lib/stacks/workspace-delete-worker.test.ts > the voc-workspace-delete job with the engineering agents and -c discardWorkspace > deletes that id's voc-agents families only, and holds no SSM grant on the engineering parameters 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 48 skipped (49)
```

```
 ✓ lib/stacks/workspace-delete-worker.test.ts > the voc-workspace-delete job with the engineering agents and -c discardWorkspace > deletes that id's voc-agents families only, and holds no SSM grant on the engineering parameters 10ms
 Test Files  1 passed (1)
      Tests  1 passed | 48 skipped (49)
```

## Reasons

- **Tests the item.** Deletes that id's voc-agents families only, and holds no SSM grant on the engineering parameters.
- **Real path.** The real stacks and the flag's reader synthesized (lib/utils/discard-workspace.ts, lib/stacks/workspace-delete-worker.ts, lib/stacks/processing-stack-consolidated.ts), the context and template read as CDK gives them; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the discard keeps the SSM grant on the engineering parameters), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.528.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 739adfa8 at ab80989d4d0395ad4675c7ef541dc4a7164ec3b7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
