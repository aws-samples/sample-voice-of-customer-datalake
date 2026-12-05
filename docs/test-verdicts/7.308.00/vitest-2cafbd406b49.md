---
item: 7.308.00
test: voc-datalake/lib/utils/workspaces-native.test.ts::the switch recorded per deployment prefix (3h-S12a-2a) > refuses a -c that turns on the false cdk.context.json records for this prefix, with no word of stranding
digest: 1e524bd382ed79607c63fc4075447fd96bb627535ed4d6ef2e23fa649aa38b4b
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

3h-S12a-2a, a deployment born on workspaces, its server half: with the projects' switch on, a project request that names no workspace is refused (409 `workspace_required`) before anything is read; the switch is recorded per deployment prefix in cdk.context.json, and a `-c` that contradicts the record fails the synth, naming the key to edit (a turn-off warning that it strands the workspaces' projects).

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/utils/workspaces-native.test.ts -t '^the switch recorded per deployment prefix \(3h-S12a-2a\) > refuses a -c that turns on the false cdk\.context\.json records for this prefix, with no word of stranding$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

## Break

The contradiction's message always warns of stranding, a turn-on against a record of off too.

```diff
diff --git a/voc-datalake/lib/utils/workspaces-native.ts b/voc-datalake/lib/utils/workspaces-native.ts
--- a/voc-datalake/lib/utils/workspaces-native.ts
+++ b/voc-datalake/lib/utils/workspaces-native.ts
@@ -79,7 +79,7 @@
 }
 
 function contradiction(prefix: string | undefined, recorded: boolean): string {
-  const undo = recorded ? ' Turning it off strands every project already in a workspace, and new ones land in the ' +
+  const undo = true ? ' Turning it off strands every project already in a workspace, and new ones land in the ' +
     "deployment's PROJECT# rows." : '';
   return `-c ${CONTEXT_KEY}=${String(!recorded)} contradicts ${FILE}, which records "${CONTEXT_KEY}": ` +
     `{"${recordKey(prefix)}": ${String(recorded)}} for ${deploymentOf(prefix)}. To change it, edit or remove that ` +
```

## Red

The recorded break replayed on this tree:

```
 × lib/utils/workspaces-native.test.ts > the switch recorded per deployment prefix (3h-S12a-2a) > refuses a -c that turns on the false cdk.context.json records for this prefix, with no word of stranding 5ms
 Test Files  1 failed (1)
      Tests  1 failed | 32 skipped (33)
 FAIL  lib/utils/workspaces-native.test.ts > the switch recorded per deployment prefix (3h-S12a-2a) > refuses a -c that turns on the false cdk.context.json records for this prefix, with no word of stranding
AssertionError: expected [Function] to throw error matching /^-c workspacesNative=true contradicts…/ but got '-c workspacesNative=true contradicts …'
- Expected:
+ Received:
```

## Green

Three runs after restoring (byte-equal), one at a time.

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
- **Re-recorded** by voc-eval3/1: on the train at 3a35cad73: 7.326.00 (the switch's deployed record) changed this test's file or a test helper it imports, so its digest moved; its assertions are unchanged. Where the recorded break no longer applied as written, the same change was made again on today's code, and the diff above is that one. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
