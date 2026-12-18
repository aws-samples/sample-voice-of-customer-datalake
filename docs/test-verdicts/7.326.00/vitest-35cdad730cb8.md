---
item: 7.326.00
test: voc-datalake/lib/app-workspaces-native.test.ts::the deployed record read back by bin/ as the CDK CLI runs it (a fake read) > fails a prefixed deployment's -c workspacesNative=false whose own parameter says on
digest: 5c290dea23fa63d6a4014cc92cf7338b2c953bc19ac2cf4de036be34f4b9be5a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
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

3h-S12a-2a's follow-up, the switch's deployed record: with the projects' switch on, VocCoreStack writes an SSM parameter, and a synth with the switch off that the CDK CLI runs reads it directly, in t…

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/app-workspaces-native.test.ts -t '^the deployed record read back by bin\/ as the CDK CLI runs it \(a fake read\) > fails a prefixed deployment'"'"'s -c workspacesNative=false whose own parameter says on$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose `voc-datalake` was made equal to train 2's tip (the `tree` above); re-recorded at dcf96b117: its test file changed on the train. The author's tree was not edited.

## Break

The parameter's name loses the deployment prefix: `workspacesNativeParameterName` answers `/voc/projects/workspaces-native` for every prefix. In my scratch tree at the train's landing-fixes commit (3a35cad73, voc-mp-work's HEAD); restored and checked byte for byte. (A break of the CDK app must still compile: the app synth's ts-node is strict, so an unused name is kept in use.)

```diff
diff --git a/voc-datalake/lib/utils/workspaces-native.ts b/voc-datalake/lib/utils/workspaces-native.ts
--- a/voc-datalake/lib/utils/workspaces-native.ts
+++ b/voc-datalake/lib/utils/workspaces-native.ts
@@ -164,7 +164,7 @@
 /** `/voc/projects/workspaces-native`, `/<prefix>-voc/projects/workspaces-native` on a prefixed deployment (SSM is
  *  account- and region-scoped, so neither is in the name). */
 export function workspacesNativeParameterName(prefix: string | undefined): string {
-  return prefix === undefined ? `/${PARAMETER_PATH}` : `/${prefix}-${PARAMETER_PATH}`;
+  return prefix === undefined ? `/${PARAMETER_PATH}` : `/${PARAMETER_PATH}`;
 }
 
 /** The CDK bootstrap's version parameter for `qualifier` (absent: the default), which every bootstrapped account and
```

## Red

```
 ❯ lib/app-workspaces-native.test.ts (12 tests | 1 failed | 11 skipped) 3731ms
   ❯ the deployed record read back by bin/ as the CDK CLI runs it (a fake read) (8)
     × fails a prefixed deployment's -c workspacesNative=false whose own parameter says on 3710ms
 Test Files  1 failed (1)
      Tests  1 failed | 11 skipped (12)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/app-workspaces-native.test.ts > the deployed record read back by bin/ as the CDK CLI runs it (a fake read) > fails a prefixed deployment's -c workspacesNative=false whose own parameter says on
AssertionError: expected [Function] to throw an error
- Expected:
+ Received:
 ❯ lib/app-workspaces-native.test.ts:73:8
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/app-workspaces-native.test.ts > the deployed record read back by bin/ as the CDK CLI runs it (a fake read) > fails a prefixed deployment's -c workspacesNative=false whose own parameter says on 1998ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ lib/app-workspaces-native.test.ts > the deployed record read back by bin/ as the CDK CLI runs it (a fake read) > fails a prefixed deployment's -c workspacesNative=false whose own parameter says on 1883ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ lib/app-workspaces-native.test.ts > the deployed record read back by bin/ as the CDK CLI runs it (a fake read) > fails a prefixed deployment's -c workspacesNative=false whose own parameter says on 1976ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

- **Tests the item.** Fails a prefixed deployment's -c workspacesNative=false whose own parameter says on.
- **Real path.** The real CDK app and `lib/utils/workspaces-native.ts` synthesised in the suite's test app; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the parameter's name loses the deployment prefix: `workspacesNativeParameterName` answers `/voc/projects/workspaces-native` for every prefix. In my scratch tree at the train's landing-fixes commit (3a35cad73, voc-mp-work's HEAD); restored and checked byte for byte. (A break of the CDK app must still compile: the app synth's ts-node is strict, so an unused name is kept in use.)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c): a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 739adfa8 at ab80989d4d0395ad4675c7ef541dc4a7164ec3b7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/245's; judged again on voc-eval's 23:01 split of 7.613.00's records at ab80989d4 (the CDK synth support moved).
