---
item: 7.528.00
test: voc-datalake/lib/stacks/workspace-delete-worker.test.ts::the voc-workspace-delete job with the engineering agents and -c discardWorkspace > deletes that id's voc-agents families only, and holds no SSM grant on the engineering parameters
digest: 63772b9a162e14149ff47bb598ead43eccf1902764907d40a26c2aeb73b909bb
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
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
     × deletes that id's voc-agents families only, and holds no SSM grant on the engineering parameters 9ms
 Test Files  1 failed (1)
      Tests  1 failed | 48 skipped (49)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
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

After `workspace-delete-worker.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ lib/stacks/workspace-delete-worker.test.ts > the voc-workspace-delete job with the engineering agents and -c discardWorkspace > deletes that id's voc-agents families only, and holds no SSM grant on the engineering parameters 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 48 skipped (49)
```

```
 ✓ lib/stacks/workspace-delete-worker.test.ts > the voc-workspace-delete job with the engineering agents and -c discardWorkspace > deletes that id's voc-agents families only, and holds no SSM grant on the engineering parameters 11ms
 Test Files  1 passed (1)
      Tests  1 passed | 48 skipped (49)
```

```
 ✓ lib/stacks/workspace-delete-worker.test.ts > the voc-workspace-delete job with the engineering agents and -c discardWorkspace > deletes that id's voc-agents families only, and holds no SSM grant on the engineering parameters 7ms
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
