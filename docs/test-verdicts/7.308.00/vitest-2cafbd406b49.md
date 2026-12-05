---
item: 7.308.00
test: voc-datalake/lib/utils/workspaces-native.test.ts::the switch recorded per deployment prefix (3h-S12a-2a) > refuses a -c that turns on the false cdk.context.json records for this prefix, with no word of stranding
digest: 13ca7ed668cd82a713dfacb3844f88da95e2d2791ebc28e2979514cc80e529c6
verdict: ACCEPT
evaluator: voc-eval/232
author: voc-mp-e/author
sha: dcf96b117
tree: 3986cfb25db4fa73eae6325aef677a866bc1f566
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-S12a-2a, the server side of a deployment born on workspaces: the projects' switch is recorded per deployment prefix in cdk.context.json, so a later -c cannot turn it off by mistake, and with it on…

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/utils/workspaces-native.test.ts -t '^the switch recorded per deployment prefix \(3h-S12a-2a\) > refuses a -c that turns on the false cdk\.context\.json records for this prefix, with no word of stranding$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose `voc-datalake` was made equal to train 2's tip (the `tree` above); re-recorded at dcf96b117: its test file changed on the train. The author's tree was not edited.

## Break

The contradiction's message always warns of stranding, a turn-on against a record of off too.

```diff
diff --git a/voc-datalake/lib/utils/workspaces-native.ts b/voc-datalake/lib/utils/workspaces-native.ts
--- a/voc-datalake/lib/utils/workspaces-native.ts
+++ b/voc-datalake/lib/utils/workspaces-native.ts
@@ -94,7 +94,7 @@
 }
 
 function contradiction(prefix: string | undefined, recorded: boolean): string {
-  const undo = recorded ? ' Turning it off strands every project already in a workspace, and new ones land in the ' +
+  const undo = true ? ' Turning it off strands every project already in a workspace, and new ones land in the ' +
     "deployment's PROJECT# rows." : '';
   return `-c ${CONTEXT_KEY}=${String(!recorded)} contradicts ${FILE}, which records "${CONTEXT_KEY}": ` +
     `{"${recordKey(prefix)}": ${String(recorded)}} for ${deploymentOf(prefix)}. To change it, edit or remove that ` +
```

## Red

```
     × refuses a -c that turns on the false cdk.context.json records for this prefix, with no word of stranding 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 32 skipped (33)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/utils/workspaces-native.test.ts > the switch recorded per deployment prefix (3h-S12a-2a) > refuses a -c that turns on the false cdk.context.json records for this prefix, with no word of stranding
AssertionError: expected [Function] to throw error matching /^-c workspacesNative=true contradicts…/ but got '-c workspacesNative=true contradicts …'
- Expected:
+ Received:
 ❯ lib/utils/workspaces-native.test.ts:87:8
```

The failure is the test's own expectation, shown above.

## Green

After `workspaces-native.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ lib/utils/workspaces-native.test.ts > the switch recorded per deployment prefix (3h-S12a-2a) > refuses a -c that turns on the false cdk.context.json records for this prefix, with no word of stranding 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 32 skipped (33)
```

```
 ✓ lib/utils/workspaces-native.test.ts > the switch recorded per deployment prefix (3h-S12a-2a) > refuses a -c that turns on the false cdk.context.json records for this prefix, with no word of stranding 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 32 skipped (33)
```

```
 ✓ lib/utils/workspaces-native.test.ts > the switch recorded per deployment prefix (3h-S12a-2a) > refuses a -c that turns on the false cdk.context.json records for this prefix, with no word of stranding 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 32 skipped (33)
```

## Reasons

- **Tests the item.** Refuses a -c that turns on the false cdk.context.json records for this prefix, with no word of stranding.
- **Real path.** The real switch (`lib/utils/workspaces-native.ts`) called directly; nothing mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the contradiction's message always warns of stranding, a turn-on against a record of off too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
