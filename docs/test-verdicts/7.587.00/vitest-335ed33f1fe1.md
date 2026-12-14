---
item: 7.587.00
test: voc-datalake/lib/stacks/core-buckets.test.ts::VocCoreStack bucket versioning > every expiring rule is a prefix rule, the export tag rule or the voice scratch tag rule, never a tag rule of any other tag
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/core-buckets.test.ts -t '^VocCoreStack bucket versioning > every expiring rule is a prefix rule, the export tag rule or the voice scratch tag rule, never a tag rule of any other tag$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake` of a scratch tree whose `voc-datalake` was made equal to ad1817090 with its staged landing fix (the `tree` above), recorded at ad1817090.

## Break

The voice scratch rule gets a ws/ prefix next to its tag filter.

```diff
diff --git a/voc-datalake/lib/stacks/core-buckets.ts b/voc-datalake/lib/stacks/core-buckets.ts
--- a/voc-datalake/lib/stacks/core-buckets.ts
+++ b/voc-datalake/lib/stacks/core-buckets.ts
@@ -471,7 +471,7 @@
  *  wherever the session's place is (the deployment's `scratch/voice/` or a workspace's `ws/{ws}/scratch/voice/`). */
 function voiceScratchExpiryRule(): s3.LifecycleRule {
   return {
-    id: 'voice-scratch-expiry',
+    id: 'voice-scratch-expiry', prefix: 'ws/', // voc-eval break
     tagFilters: { [VOICE_SCRATCH_TAG_KEY]: VOICE_SCRATCH_TAG_VALUE },
     expiration: cdk.Duration.days(SCRATCH_EXPIRATION_DAYS),
     noncurrentVersionExpiration: cdk.Duration.days(SCRATCH_EXPIRATION_DAYS),
```

## Red

```
     × every expiring rule is a prefix rule, the export tag rule or the voice scratch tag rule, never a tag rule of any other tag 9ms
 Test Files  1 failed (1)
      Tests  1 failed | 42 skipped (43)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/core-buckets.test.ts > VocCoreStack bucket versioning > every expiring rule is a prefix rule, the export tag rule or the voice scratch tag rule, never a tag rule of any other tag
AssertionError: expected [ Array(2) ] to strictly equal [ { Id: 'export-expiry', …(4) }, …(1) ]
- Expected
+ Received
+     "Prefix": "ws/",
 ❯ lib/stacks/core-buckets.test.ts:216:20
```

## Green

After the file was copied back and compared byte-identical:

```
✓ lib/stacks/core-buckets.test.ts > VocCoreStack bucket versioning > every expiring rule is a prefix rule, the export tag rule or the voice scratch tag rule, never a tag rule of any other tag 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 42 skipped (43)
```

```
✓ lib/stacks/core-buckets.test.ts > VocCoreStack bucket versioning > every expiring rule is a prefix rule, the export tag rule or the voice scratch tag rule, never a tag rule of any other tag 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 42 skipped (43)
```

```
✓ lib/stacks/core-buckets.test.ts > VocCoreStack bucket versioning > every expiring rule is a prefix rule, the export tag rule or the voice scratch tag rule, never a tag rule of any other tag 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 42 skipped (43)
```

## Reasons

- **Tests the item.** Every expiring rule is a prefix rule, the export tag rule or the voice scratch tag rule, never a tag rule of any other tag.
- **Real path.** A rule on ws/ sits over every workspace's raw/ and silver/, kept off them only by the tag.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the voice scratch rule gets a ws/ prefix next to its tag filter), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/248 on voc-lead's train 60 (at f48e8a99a, tree f88d9778): train 60 (7.594.00, the D1 fix) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's, by the gate's pinned `-t` (the whole name, anchored). The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 60 (at f48e8a99a with its validate's two fixes staged, tree 861e6e53): the validate's jscpd fix made core-buckets.test.ts's two new tests share its `rawBucketStatements` helper, which moved this test's digest (its file). The Break is the earlier verdict's own; the Red and Green above are this run's, by the gate's pinned `-t`. The Item, Command and Reasons are the earlier verdict's, which still hold.
