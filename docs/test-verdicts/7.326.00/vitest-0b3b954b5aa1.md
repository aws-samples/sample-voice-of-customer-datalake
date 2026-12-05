---
item: 7.326.00
test: voc-datalake/lib/app-workspaces-native.test.ts::the deployed record read back by bin/ as the CDK CLI runs it (a fake read) > fails the synth closed when the app finds no usable credentials while the CLI has the account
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/app-workspaces-native.test.ts -t '^the deployed record read back by bin\/ as the CDK CLI runs it \(a fake read\) > fails the synth closed when the app finds no usable credentials while the CLI has the account$'
```

Every run below is this command with `--reporter=verbose` appended: vitest's default reporter prints no line for a
fast passing test when its output is not a terminal, and the verbose one prints each test's line; it changes nothing
of what runs. The red run is the test files' whole run on the break (the same suite, no `-t`).

## Break

No usable credentials passes: the `no-credentials` branch returns. In my scratch tree at the train's landing-fixes commit (3a35cad73, voc-mp-work's HEAD); restored and checked byte for byte. (A break of the CDK app must still compile: the app synth's ts-node is strict, so an unused name is kept in use.)

```diff
diff --git a/voc-datalake/lib/utils/workspaces-native.ts b/voc-datalake/lib/utils/workspaces-native.ts
index e8dbd9b47..b87d9079f 100644
--- a/voc-datalake/lib/utils/workspaces-native.ts
+++ b/voc-datalake/lib/utils/workspaces-native.ts
@@ -246,6 +246,7 @@ function unreadNote(prefix: string | undefined, parameterName: string, why: stri
 function judgeDeployedRead(read: DeployedRead, prefix: string | undefined): void {
   const parameterName = workspacesNativeParameterName(prefix);
   if (read.kind === 'no-credentials') {
+    if (prefix === prefix) return;
     throw new Error(readRefusal(prefix, parameterName, "could not run: the app's own AWS SDK found no usable " +
       'credentials (none, an expired SSO session, an MFA profile it cannot prompt for, a failed instance metadata ' +
       "read), while the CDK CLI has the deployment's account", SET_PROFILE));
```

## Red

The test files run on this break (1 of 13 red, this one); this test's failure, at its own expectation:

```
 FAIL  lib/app-workspaces-native.test.ts > the deployed record read back by bin/ as the CDK CLI runs it (a fake read) > fails the synth closed when the app finds no usable credentials while the CLI has the account
AssertionError: expected [Function] to throw an error

- Expected:
null

+ Received:
undefined

 ❯ lib/app-workspaces-native.test.ts:102:61
    100|   it('fails the synth closed when the app finds no usable credentials …
    101|     const deployedRead = reading({ kind: 'no-credentials' });
    102|     expect(() => synthApp({}, undefined, { deployedRead })).toThrow(ne…
       |                                                             ^
    103|       `${PARAMETER}.*could not run: the app's own AWS SDK found no usa…
    104|   }, SYNTH_TIMEOUT_MS);


 Test Files  1 failed | 1 passed (2)
      Tests  1 failed | 12 passed (13)
```

## Green

Three runs of the command above after restoring the file (byte-equal), one at a time. The vitest runner ran on Node 22.23.4
(this session's PATH); the app synth the whole-app tests start ran on Node 24.22.3, the line's pin.

```
 ✓ lib/app-workspaces-native.test.ts > the deployed record read back by bin/ as the CDK CLI runs it (a fake read) > fails the synth closed when the app finds no usable credentials while the CLI has the account 5655ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ lib/app-workspaces-native.test.ts > the deployed record read back by bin/ as the CDK CLI runs it (a fake read) > fails the synth closed when the app finds no usable credentials while the CLI has the account 5701ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ lib/app-workspaces-native.test.ts > the deployed record read back by bin/ as the CDK CLI runs it (a fake read) > fails the synth closed when the app finds no usable credentials while the CLI has the account 5738ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

The whole CDK app synthesized through bin/ as the CLI runs it, its one AWS read faked at the SDK edge (the parameter's answer, the bootstrap's answer, the credentials), so the app's own `checkDeployedRecord` and `judgeDeployedRead` decide. No usable credentials for the app while the CLI has the account fails closed. Red when it passes.
