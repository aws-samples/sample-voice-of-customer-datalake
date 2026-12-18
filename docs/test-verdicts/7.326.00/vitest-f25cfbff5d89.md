---
item: 7.326.00
test: voc-datalake/lib/app-workspaces-native.test.ts::the deployed record read back by bin/ as the CDK CLI runs it (a fake read) > fails the synth closed when the read fails, naming ssm:GetParameter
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/app-workspaces-native.test.ts -t '^the deployed record read back by bin\/ as the CDK CLI runs it \(a fake read\) > fails the synth closed when the read fails, naming ssm:GetParameter$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose `voc-datalake` was made equal to train 2's tip (the `tree` above); re-recorded at dcf96b117: 7.338.00 rewrote the advice the earlier break edited, so the break is now that advice's own (the grant put before the retry again). The author's tree was not edited.

## Break

The `other` cause's advice puts the grant before a retry again (the base's words).

```diff
diff --git a/voc-datalake/lib/utils/workspaces-native.ts b/voc-datalake/lib/utils/workspaces-native.ts
--- a/voc-datalake/lib/utils/workspaces-native.ts
+++ b/voc-datalake/lib/utils/workspaces-native.ts
@@ -256,8 +256,7 @@
         'on it (grant it)',
       credentials: `the app's own credentials were refused or could not be obtained: refresh them, or ${SET_PROFILE}`,
       // Throttling, the network, or an answer without a value (which no retry fixes): a denial is `denied`'s.
-      other: 'retry once the error has passed (a throttle, the network); if it persists, check that the parameter ' +
-        'holds a value and that the credentials have ssm:GetParameter on it',
+      other: 'give the credentials ssm:GetParameter on it, or retry once the error has passed',
     };
     const remedy = remedies[read.cause];
     throw new Error(readRefusal(prefix, parameterName, `failed: ${read.error}`, remedy));
```

## Red

```
 ❯ lib/app-workspaces-native.test.ts (12 tests | 1 failed | 11 skipped) 1853ms
   ❯ the deployed record read back by bin/ as the CDK CLI runs it (a fake read) (8)
     × fails the synth closed when the read fails, naming ssm:GetParameter 1833ms
 Test Files  1 failed (1)
      Tests  1 failed | 11 skipped (12)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/app-workspaces-native.test.ts > the deployed record read back by bin/ as the CDK CLI runs it (a fake read) > fails the synth closed when the read fails, naming ssm:GetParameter
AssertionError: expected [Function] to throw error matching /The read of SSM parameter \/voc\/…/voc\ but got 'app synth failed:\nLoaded 7 plugins: …'
- Expected:
/The read of SSM parameter \/voc\/projects\/workspaces-native.*failed: ThrottlingException: slow\..*stops here: retry once the error has passed.*ssm:GetParameter on it/
+ Received:
"app synth failed:
❌ The read of SSM parameter /voc/projects/workspaces-native, the projects' switch as deployed for the deployment without a prefix, failed: ThrottlingException: slow. A synth with the switch off reads it to refuse turning a deployment born on workspaces off, so it stops here: give the credentials ssm:GetParameter on it, or retry once the error has passed, then synthesize again.
Command failed: node -r <scratch>/voc-datalake/node_modules/ts-node/register/index.js -r <scratch>/voc-datalake/lib/test-support/fake-deployed-record-read.ts <scratch>/voc-datalake/bin/voc-datalake.ts
❌ The read of SSM parameter /voc/projects/workspaces-native, the projects' switch as deployed for the deployment without a prefix, failed: ThrottlingException: slow. A synth with the switch off reads it to refuse turning a deployment born on workspaces off, so it stops here: give the credentials ssm:GetParameter on it, or retry once the error has passed, then synthesize again.
 ❯ lib/app-workspaces-native.test.ts:83:61
     82|     const deployedRead = reading({ kind: 'failed', error: 'ThrottlingE…
     84|       `${PARAMETER}.*failed: ThrottlingException: slow\\..*stops here:…
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/app-workspaces-native.test.ts > the deployed record read back by bin/ as the CDK CLI runs it (a fake read) > fails the synth closed when the read fails, naming ssm:GetParameter 1922ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ lib/app-workspaces-native.test.ts > the deployed record read back by bin/ as the CDK CLI runs it (a fake read) > fails the synth closed when the read fails, naming ssm:GetParameter 1810ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ lib/app-workspaces-native.test.ts > the deployed record read back by bin/ as the CDK CLI runs it (a fake read) > fails the synth closed when the read fails, naming ssm:GetParameter 1923ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

- **Tests the item.** Fails the synth closed when the read fails, naming ssm:GetParameter.
- **Real path.** The real CDK app and `lib/utils/workspaces-native.ts`'s deployed-record read synthesised in the suite's test app (bin/ as the CDK CLI runs it), the SSM read faked at its seam; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the `other` cause's advice puts the grant before a retry again (the base's words)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c): a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 739adfa8 at ab80989d4d0395ad4675c7ef541dc4a7164ec3b7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/245's; judged again on voc-eval's 23:01 split of 7.613.00's records at ab80989d4 (the CDK synth support moved).
