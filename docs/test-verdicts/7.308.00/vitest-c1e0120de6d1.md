---
item: 7.308.00
test: voc-datalake/lib/utils/workspaces-native.test.ts::the switch recorded per deployment prefix (3h-S12a-2a) > names cdk.context.json, not the -c, for a record not keyed by prefix or a value not a boolean
digest: 384250db172080617d065df89d714040c69e97eb449e323978d763e600bb59b1
verdict: ACCEPT
evaluator: voc-eval/246
author: voc-mp-e/author
sha: aa999a39c
tree: 0f0f4670ad245fb1b989da50be88b4141ed23e6e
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/utils/workspaces-native.test.ts -t '^the switch recorded per deployment prefix \(3h-S12a-2a\) > names cdk\.context\.json, not the -c, for a record not keyed by prefix or a value not a boolean$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose `voc-datalake` was made equal to train 2's tip (the `tree` above); re-recorded at dcf96b117: its test file changed on the train. The author's tree was not edited.

## Break

A record not keyed by prefix is named as the -c, not cdk.context.json.

```diff
diff --git a/voc-datalake/lib/utils/workspaces-native.ts b/voc-datalake/lib/utils/workspaces-native.ts
--- a/voc-datalake/lib/utils/workspaces-native.ts
+++ b/voc-datalake/lib/utils/workspaces-native.ts
@@ -84,7 +84,7 @@
   if (record === undefined) return undefined;
   const parsed = z.record(z.string(), z.unknown()).safeParse(record);
   if (!parsed.success) {
-    throw new Error(`Invalid "${CONTEXT_KEY}" in ${FILE}: ${JSON.stringify(record)}. Record the switch per ` +
+    throw new Error(`Invalid -c ${CONTEXT_KEY}=${JSON.stringify(record)}. Record the switch per ` +
       `deployment prefix, e.g. {"b": true}, with "${UNPREFIXED_KEY}" for the deployment without one.`);
   }
   const value = parsed.data[recordKey(prefix)];
```

## Red

```
     × names cdk.context.json, not the -c, for a record not keyed by prefix or a value not a boolean 15ms
 Test Files  1 failed (1)
      Tests  1 failed | 32 skipped (33)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/utils/workspaces-native.test.ts > the switch recorded per deployment prefix (3h-S12a-2a) > names cdk.context.json, not the -c, for a record not keyed by prefix or a value not a boolean
AssertionError: expected [Function] to throw error matching /^Invalid "workspacesNative" in voc…/cdk but got 'Invalid -c workspacesNative=true. Rec…'
- Expected:
+ Received:
 ❯ lib/utils/workspaces-native.test.ts:110:61
```

## Green

After the file was copied back and compared byte-identical:

```
✓ lib/utils/workspaces-native.test.ts > the switch recorded per deployment prefix (3h-S12a-2a) > names cdk.context.json, not the -c, for a record not keyed by prefix or a value not a boolean 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 32 skipped (33)
```

```
✓ lib/utils/workspaces-native.test.ts > the switch recorded per deployment prefix (3h-S12a-2a) > names cdk.context.json, not the -c, for a record not keyed by prefix or a value not a boolean 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 32 skipped (33)
```

```
✓ lib/utils/workspaces-native.test.ts > the switch recorded per deployment prefix (3h-S12a-2a) > names cdk.context.json, not the -c, for a record not keyed by prefix or a value not a boolean 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 32 skipped (33)
```

## Reasons

- **Tests the item.** Names cdk.context.json, not the -c, for a record not keyed by prefix or a value not a boolean.
- **Real path.** The real switch (`lib/utils/workspaces-native.ts`) called directly; nothing mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a record not keyed by prefix is named as the -c, not cdk.context.json), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Re-recorded** by voc-eval/246 on voc-lead's train 17 (at aa999a39c, 7.407.00 staged): 7.407.00 moved the pin to Node 26.13.1, which edited this test's file and moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
