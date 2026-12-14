---
item: 7.587.00
test: voc-datalake/lib/stacks/core-buckets.test.ts::VocCoreStack bucket versioning > pins the voice scratch window: 2 days, scratch/'s, under the deployment's place and a workspace's
digest: 7946d1784847f78f2be9eb8564b43310285cd8af8d980fbdcb259bdbfb67a58c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 4ae05222f
tree: 23ebca9e53ede73c1902b0a4e699d5bd8ec4ccbc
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
   → expected 'ws/*/scratch/voice/' to be 'ws/ws_??????????????????????????/scra…' // Object.is equality
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/core-buckets.test.ts > VocCoreStack bucket versioning > pins the voice scratch window: 2 days, scratch/'s, under the deployment's place and a workspace's
AssertionError: expected 'ws/*/scratch/voice/' to be 'ws/ws_??????????????????????????/scra…' // Object.is equality
Expected: "ws/ws_??????????????????????????/scratch/voice/"
Received: "ws/*/scratch/voice/"
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ lib/stacks/core-buckets.test.ts > VocCoreStack bucket versioning > pins the voice scratch window: 2 days, scratch/'s, under the deployment's place and a workspace's 1ms
Test Files  1 passed (1)
Tests  1 passed | 43 skipped (44)
```

```
✓ lib/stacks/core-buckets.test.ts > VocCoreStack bucket versioning > pins the voice scratch window: 2 days, scratch/'s, under the deployment's place and a workspace's 1ms
Test Files  1 passed (1)
Tests  1 passed | 43 skipped (44)
```

```
✓ lib/stacks/core-buckets.test.ts > VocCoreStack bucket versioning > pins the voice scratch window: 2 days, scratch/'s, under the deployment's place and a workspace's 1ms
Test Files  1 passed (1)
Tests  1 passed | 43 skipped (44)
```

## Reasons

- **Tests the item.** Pins the voice scratch window: 2 days, scratch/'s, under the deployment's place and a workspace's.
- **Real path.** IAM's * crosses '/', so the grants and denies reach any key ending in scratch/voice/ under ws/, across workspaces.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the workspace voice scratch pattern uses * for the workspace id), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/248 on voc-lead's train 60 (at f48e8a99a, tree f88d9778): train 60 (7.594.00, the D1 fix) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's, by the gate's pinned `-t` (the whole name, anchored). The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 60 (at f48e8a99a with its validate's two fixes staged, tree 861e6e53): the validate's jscpd fix made core-buckets.test.ts's two new tests share its `rawBucketStatements` helper, which moved this test's digest (its file). The Break is the earlier verdict's own; the Red and Green above are this run's, by the gate's pinned `-t`. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 23ebca9e at 4ae05222f (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 4ae05222f as 7.587.00, taken for voc-eval/248 (voc-lead's 16:35, which gave voc-eval2 core-buckets.test.ts's moved 7.587.00 entries at 7.594.00's deploy fix): a later carry edited this test's file or its chain, which moved its digest.
