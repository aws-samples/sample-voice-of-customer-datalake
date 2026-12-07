---
item: 7.326.00
test: voc-datalake/lib/app-workspaces-native.test.ts::the deployed record read back by bin/ as the CDK CLI runs it (a fake read) > fails the synth closed when the app finds no usable credentials while the CLI has the account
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/app-workspaces-native.test.ts -t '^the deployed record read back by bin\/ as the CDK CLI runs it \(a fake read\) > fails the synth closed when the app finds no usable credentials while the CLI has the account$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose `voc-datalake` was made equal to train 2's tip (the `tree` above); re-recorded at dcf96b117: its test file changed on the train. The author's tree was not edited.

## Break

No usable credentials passes: the `no-credentials` branch returns. In my scratch tree at the train's landing-fixes commit (3a35cad73, voc-mp-work's HEAD); restored and checked byte for byte. (A break of the CDK app must still compile: the app synth's ts-node is strict, so an unused name is kept in use.)

```diff
diff --git a/voc-datalake/lib/utils/workspaces-native.ts b/voc-datalake/lib/utils/workspaces-native.ts
--- a/voc-datalake/lib/utils/workspaces-native.ts
+++ b/voc-datalake/lib/utils/workspaces-native.ts
@@ -246,6 +246,7 @@
 function judgeDeployedRead(read: DeployedRead, prefix: string | undefined): void {
   const parameterName = workspacesNativeParameterName(prefix);
   if (read.kind === 'no-credentials') {
+    if (prefix === prefix) return;
     throw new Error(readRefusal(prefix, parameterName, "could not run: the app's own AWS SDK found no usable " +
       'credentials (none, an expired SSO session, an MFA profile it cannot prompt for, a failed instance metadata ' +
       "read), while the CDK CLI has the deployment's account", SET_PROFILE));
```

## Red

```
     × fails the synth closed when the app finds no usable credentials while the CLI has the account 8852ms
 Test Files  1 failed (1)
      Tests  1 failed | 11 skipped (12)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/app-workspaces-native.test.ts > the deployed record read back by bin/ as the CDK CLI runs it (a fake read) > fails the synth closed when the app finds no usable credentials while the CLI has the account
AssertionError: expected [Function] to throw an error
- Expected:
+ Received:
 ❯ lib/app-workspaces-native.test.ts:103:61
```

## Green

After the file was copied back and compared byte-identical:

```
✓ lib/app-workspaces-native.test.ts > the deployed record read back by bin/ as the CDK CLI runs it (a fake read) > fails the synth closed when the app finds no usable credentials while the CLI has the account 6188ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
✓ lib/app-workspaces-native.test.ts > the deployed record read back by bin/ as the CDK CLI runs it (a fake read) > fails the synth closed when the app finds no usable credentials while the CLI has the account 7900ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
✓ lib/app-workspaces-native.test.ts > the deployed record read back by bin/ as the CDK CLI runs it (a fake read) > fails the synth closed when the app finds no usable credentials while the CLI has the account 6598ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

- **Tests the item.** Fails the synth closed when the app finds no usable credentials while the CLI has the account.
- **Real path.** The real CDK app and `lib/utils/workspaces-native.ts` synthesised in the suite's test app; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (no usable credentials passes: the `no-credentials` branch returns. In my scratch tree at the train's landing-fixes commit (3a35cad73, voc-mp-work's HEAD); restored and checked byte for byte. (A break of the CDK app must still compile: the app synth's ts-node is strict, so an unused name is kept in use.)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c): a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
