---
item: 7.587.00
test: voc-datalake/lib/stacks/core-buckets.test.ts::VocCoreStack bucket versioning > pins the voice scratch window: 2 days, scratch/'s, under the deployment's place and a workspace's
digest: 8f565a61f12578cbf6f68320f24909a134cd4865b9cbe4e39f0cc24e96db18b4
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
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
     × pins the voice scratch window: 2 days, scratch/'s, under the deployment's place and a workspace's 3ms
 Test Files  1 failed (1)
      Tests  1 failed | 41 skipped (42)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/core-buckets.test.ts > VocCoreStack bucket versioning > pins the voice scratch window: 2 days, scratch/'s, under the deployment's place and a workspace's
AssertionError: expected 'ws/*/scratch/voice/' to be 'ws/ws_??????????????????????????/scra…' // Object.is equality
Expected: "ws/ws_??????????????????????????/scratch/voice/"
Received: "ws/*/scratch/voice/"
 ❯ lib/stacks/core-buckets.test.ts:191:44
```

The failure is the test's own expectation, shown above.

## Green

After `core-buckets.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ lib/stacks/core-buckets.test.ts > VocCoreStack bucket versioning > pins the voice scratch window: 2 days, scratch/'s, under the deployment's place and a workspace's 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 41 skipped (42)
```

```
 ✓ lib/stacks/core-buckets.test.ts > VocCoreStack bucket versioning > pins the voice scratch window: 2 days, scratch/'s, under the deployment's place and a workspace's 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 41 skipped (42)
```

```
 ✓ lib/stacks/core-buckets.test.ts > VocCoreStack bucket versioning > pins the voice scratch window: 2 days, scratch/'s, under the deployment's place and a workspace's 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 41 skipped (42)
```

## Reasons

- **Tests the item.** Pins the voice scratch window: 2 days, scratch/'s, under the deployment's place and a workspace's.
- **Real path.** IAM's * crosses '/', so the grants and denies reach any key ending in scratch/voice/ under ws/, across workspaces.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the workspace voice scratch pattern uses * for the workspace id), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
