---
item: 7.326.00
test: voc-datalake/lib/app-workspaces-native.test.ts::workspacesNative=true > writes the deployed record in VocCoreStack alone, kept on a stack delete as the tables are
digest: b2b913e9f5a36b7185692d8ff3d9a6391c7e5531865b01fd4a3cb943fc6978fe
verdict: ACCEPT
evaluator: voc-eval/245
author: voc-mp-e/author
sha: 43aa2230c
tree: 04d61e96e75ad613745f44188aa8cc567cdd763e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-S12a-2a's follow-up, the switch's deployed record: with the projects' switch on, VocCoreStack writes an SSM parameter, and a synth with the switch off that the CDK CLI runs reads it directly, in t…

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/app-workspaces-native.test.ts -t '^workspacesNative=true > writes the deployed record in VocCoreStack alone, kept on a stack delete as the tables are$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose `voc-datalake` was made equal to train 2's tip (the `tree` above); re-recorded at dcf96b117: its test file changed on the train. The author's tree was not edited.

## Break

The record destroyed with its stack: `applyRemovalPolicy(cdk.RemovalPolicy.DESTROY)` for the data-protection policy. In my scratch tree at the train's landing-fixes commit (3a35cad73, voc-mp-work's HEAD); restored and checked byte for byte. (A break of the CDK app must still compile: the app synth's ts-node is strict, so an unused name is kept in use.)

```diff
diff --git a/voc-datalake/lib/utils/workspaces-native.ts b/voc-datalake/lib/utils/workspaces-native.ts
--- a/voc-datalake/lib/utils/workspaces-native.ts
+++ b/voc-datalake/lib/utils/workspaces-native.ts
@@ -325,7 +325,7 @@
     stringValue: DEPLOYED_ON,
     description: "The projects' switch (workspacesNative) is on for this deployment: its projects live in " +
       'workspaces. Delete only to turn the switch off on purpose (docs/deployment.md).',
-  }).applyRemovalPolicy(dataProtectionOf(stack).removalPolicy);
+  }).applyRemovalPolicy(dataProtectionOf(stack) ? cdk.RemovalPolicy.DESTROY : cdk.RemovalPolicy.DESTROY);
 }
 
 /** On a refused synth: the assembly's manifest in `outdir` (`CDK_OUTDIR`, set by the CDK CLI), removed if a
```

## Red

```
     × writes the deployed record in VocCoreStack alone, kept on a stack delete as the tables are 86ms
 Test Files  1 failed (1)
      Tests  1 failed | 11 skipped (12)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/app-workspaces-native.test.ts > workspacesNative=true > writes the deployed record in VocCoreStack alone, kept on a stack delete as the tables are
AssertionError: expected [ { stack: 'VocCoreStack', …(3) } ] to strictly equal [ { stack: 'VocCoreStack', …(3) } ]
- Expected
+ Received
-     "DeletionPolicy": "RetainExceptOnCreate",
+     "DeletionPolicy": "Delete",
 ❯ lib/app-workspaces-native.test.ts:59:21
```

## Green

After the file was copied back and compared byte-identical:

```
✓ lib/app-workspaces-native.test.ts > workspacesNative=true > writes the deployed record in VocCoreStack alone, kept on a stack delete as the tables are 15ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
✓ lib/app-workspaces-native.test.ts > workspacesNative=true > writes the deployed record in VocCoreStack alone, kept on a stack delete as the tables are 16ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
✓ lib/app-workspaces-native.test.ts > workspacesNative=true > writes the deployed record in VocCoreStack alone, kept on a stack delete as the tables are 22ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

- **Tests the item.** Writes the deployed record in VocCoreStack alone, kept on a stack delete as the tables are.
- **Real path.** The real CDK app and `lib/utils/workspaces-native.ts` synthesised in the suite's test app; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the record destroyed with its stack: `applyRemovalPolicy(cdk.RemovalPolicy.DESTROY)` for the data-protection policy. In my scratch tree at the train's landing-fixes commit (3a35cad73, voc-mp-work's HEAD); restored and checked byte for byte. (A break of the CDK app must still compile: the app synth's ts-node is strict, so an unused name is kept in use.)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c): a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
