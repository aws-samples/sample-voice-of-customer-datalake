---
item: 7.587.00
test: voc-datalake/lib/stacks/core-buckets.test.ts::VocCoreStack bucket versioning > pins the voice scratch window: 2 days, scratch/'s, under the deployment's place and a workspace's
digest: 5a40ff3d51e2d4830be5c29bc652c84badf5e4a46d748c64cfd18654dcaaad9e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: f48e8a99a
tree: 861e6e53b2f55bff4c930e379cc19e6ab6c70818
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's "Fix it first" (08:51 UTC 12-13; voc-mp-h's S2 found the gap, tenet 6 and D8): a workspace's voice session kept its evidence and transcript parts under the deployment's scratch/voice/<ses…

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/core-buckets.test.ts -t '^VocCoreStack bucket versioning > pins the voice scratch window: 2 days, scratch\/'"'"'s, under the deployment'"'"'s place and a workspace'"'"'s$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake` of a scratch tree whose `voc-datalake` was made equal to ad1817090 with its staged landing fix (the `tree` above), recorded at ad1817090.

## Break

The workspace voice scratch pattern uses * for the workspace id.

```diff
diff --git a/voc-datalake/lib/stacks/core-buckets.ts b/voc-datalake/lib/stacks/core-buckets.ts
--- a/voc-datalake/lib/stacks/core-buckets.ts
+++ b/voc-datalake/lib/stacks/core-buckets.ts
@@ -164,7 +164,7 @@
  * session's evidence and transcript parts, under the workspace so its delete reaches them
  * (lambda/shared/voice_sessions.py `scratch_prefix`). One workspace id per pattern.
  */
-export const WORKSPACE_VOICE_SCRATCH_PREFIX = `${WORKSPACE_DATA_PREFIX}${WORKSPACE_ID_PATTERN}/scratch/voice/`;
+export const WORKSPACE_VOICE_SCRATCH_PREFIX = `${WORKSPACE_DATA_PREFIX}*/scratch/voice/`; // voc-eval break
 /**
  * The tag every voice scratch object carries (`voc-scratch=voice`, lambda/shared/voice_sessions.py `SCRATCH_TAGGING`,
  * the relay's store.ts), and the one thing the voice scratch's lifecycle rule matches: a lifecycle prefix cannot name
```

## Red

```
     × pins the voice scratch window: 2 days, scratch/'s, under the deployment's place and a workspace's 4ms
 Test Files  1 failed (1)
      Tests  1 failed | 42 skipped (43)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/core-buckets.test.ts > VocCoreStack bucket versioning > pins the voice scratch window: 2 days, scratch/'s, under the deployment's place and a workspace's
AssertionError: expected 'ws/*/scratch/voice/' to be 'ws/ws_??????????????????????????/scra…' // Object.is equality
Expected: "ws/ws_??????????????????????????/scratch/voice/"
Received: "ws/*/scratch/voice/"
 ❯ lib/stacks/core-buckets.test.ts:191:44
```

## Green

After the file was copied back and compared byte-identical:

```
✓ lib/stacks/core-buckets.test.ts > VocCoreStack bucket versioning > pins the voice scratch window: 2 days, scratch/'s, under the deployment's place and a workspace's 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 42 skipped (43)
```

```
✓ lib/stacks/core-buckets.test.ts > VocCoreStack bucket versioning > pins the voice scratch window: 2 days, scratch/'s, under the deployment's place and a workspace's 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 42 skipped (43)
```

```
✓ lib/stacks/core-buckets.test.ts > VocCoreStack bucket versioning > pins the voice scratch window: 2 days, scratch/'s, under the deployment's place and a workspace's 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 42 skipped (43)
```

## Reasons

- **Tests the item.** Pins the voice scratch window: 2 days, scratch/'s, under the deployment's place and a workspace's.
- **Real path.** IAM's * crosses '/', so the grants and denies reach any key ending in scratch/voice/ under ws/, across workspaces.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the workspace voice scratch pattern uses * for the workspace id), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/248 on voc-lead's train 60 (at f48e8a99a, tree f88d9778): train 60 (7.582.00 to 7.591.00) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's, by the gate's pinned `-t` (the whole name, anchored). The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 60 (at f48e8a99a with its validate's two fixes staged, tree 861e6e53): the validate's jscpd fix made core-buckets.test.ts's two new tests share its `rawBucketStatements` helper, which moved this test's digest (its file). The Break is the earlier verdict's own; the Red and Green above are this run's, by the gate's pinned `-t`. The Item, Command and Reasons are the earlier verdict's, which still hold.
