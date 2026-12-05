---
item: 7.326.00
test: voc-datalake/lib/app-workspaces-native.test.ts::workspacesNative=true > writes the deployed record in VocCoreStack alone, kept on a stack delete as the tables are
digest: d57a56673a1485c2262230f2039e78a7bda6d0ce9ef4e1ec4ee06fad95cb2eb7
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/author
sha: 3a35cad73b128a20ffa7b746ada12ae80d8581e5
tree: 6d50bd377617f86a683cd066d7f8637b37b34377
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The projects' switch's deployed record (3h-S12a-2a's follow-up): with the switch on, VocCoreStack writes an SSM parameter recording it, kept on a stack delete as the tables are; a synth with the switch off that the CDK CLI runs reads it back in the deployment's own account and stops, writing no assembly (a stale manifest removed), when it says on, holds anything else, cannot be read, comes from another account, or cannot be confirmed as the deployment's; only the deployment's own "not found" passes.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/app-workspaces-native.test.ts -t '^workspacesNative=true > writes the deployed record in VocCoreStack alone, kept on a stack delete as the tables are$'
```

Every run below is this command with `--reporter=verbose` appended: vitest's default reporter prints no line for a
fast passing test when its output is not a terminal, and the verbose one prints each test's line; it changes nothing
of what runs. The red run is the test files' whole run on the break (the same suite, no `-t`).

## Break

The record destroyed with its stack: `applyRemovalPolicy(cdk.RemovalPolicy.DESTROY)` for the data-protection policy. In my scratch tree at the train's landing-fixes commit (3a35cad73, voc-mp-work's HEAD); restored and checked byte for byte. (A break of the CDK app must still compile: the app synth's ts-node is strict, so an unused name is kept in use.)

```diff
diff --git a/voc-datalake/lib/utils/workspaces-native.ts b/voc-datalake/lib/utils/workspaces-native.ts
index e8dbd9b47..45115542b 100644
--- a/voc-datalake/lib/utils/workspaces-native.ts
+++ b/voc-datalake/lib/utils/workspaces-native.ts
@@ -323,7 +323,7 @@ export function writeDeployedRecord(stack: cdk.Stack, prefix: string | undefined
     stringValue: DEPLOYED_ON,
     description: "The projects' switch (workspacesNative) is on for this deployment: its projects live in " +
       'workspaces. Delete only to turn the switch off on purpose (docs/deployment.md).',
-  }).applyRemovalPolicy(dataProtectionOf(stack).removalPolicy);
+  }).applyRemovalPolicy(dataProtectionOf(stack) ? cdk.RemovalPolicy.DESTROY : cdk.RemovalPolicy.DESTROY);
 }
 
 /** On a refused synth: the assembly's manifest in `outdir` (`CDK_OUTDIR`, set by the CDK CLI), removed if a
```

## Red

The test files run on this break (1 of 13 red, this one); this test's failure, at its own expectation:

```
 FAIL  lib/app-workspaces-native.test.ts > workspacesNative=true > writes the deployed record in VocCoreStack alone, kept on a stack delete as the tables are
AssertionError: expected [ { stack: 'VocCoreStack', …(3) } ] to strictly equal [ { stack: 'VocCoreStack', …(3) } ]

- Expected
+ Received

  [
    {
-     "DeletionPolicy": "RetainExceptOnCreate",
+     "DeletionPolicy": "Delete",
      "name": "/voc/projects/workspaces-native",
      "stack": "VocCoreStack",
      "value": "true",
    },
  ]

 ❯ lib/app-workspaces-native.test.ts:59:21
     57|       .map(({ Properties: p, DeletionPolicy }) => ({ stack, name: p?.N…
     58|       .filter((record) => record.name === PARAMETER));
     59|     expect(records).toStrictEqual([
       |                     ^
     60|       { stack: 'VocCoreStack', name: PARAMETER, value: DEPLOYED_ON, De…
     61|   }, SYNTH_TIMEOUT_MS);


 Test Files  1 failed | 1 passed (2)
      Tests  1 failed | 12 passed (13)
```

## Green

Three runs of the command above after restoring the file (byte-equal), one at a time. The vitest runner ran on Node 22.23.4
(this session's PATH); the app synth the whole-app tests start ran on Node 24.22.3, the line's pin.

```
 ✓ lib/app-workspaces-native.test.ts > workspacesNative=true > writes the deployed record in VocCoreStack alone, kept on a stack delete as the tables are 11ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ lib/app-workspaces-native.test.ts > workspacesNative=true > writes the deployed record in VocCoreStack alone, kept on a stack delete as the tables are 16ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ lib/app-workspaces-native.test.ts > workspacesNative=true > writes the deployed record in VocCoreStack alone, kept on a stack delete as the tables are 67ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

The synthesized VocCoreStack (and no other stack) holds the parameter, its name and value literal, with the tables' retain policy. Red when the record is destroyed with its stack, which would lose the switch's fact on a stack replacement.
