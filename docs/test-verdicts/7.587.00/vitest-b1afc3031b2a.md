---
item: 7.587.00
test: voc-datalake/lib/stacks/core-buckets.test.ts::VocCoreStack bucket versioning > RawDataBucket keeps every version outside scratch/ and the tagged exports: no workspace noncurrent rule (deletes remove their versions)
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/core-buckets.test.ts -t '^VocCoreStack bucket versioning > RawDataBucket keeps every version outside scratch\/ and the tagged exports: no workspace noncurrent rule \(deletes remove their versions\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake` of a scratch tree whose `voc-datalake` was made equal to ad1817090 with its staged landing fix (the `tree` above), recorded at ad1817090.

## Break

The voice scratch rule copies the export's 10-day window instead of scratch's 2 days.

```diff
diff --git a/voc-datalake/lib/stacks/core-buckets.ts b/voc-datalake/lib/stacks/core-buckets.ts
--- a/voc-datalake/lib/stacks/core-buckets.ts
+++ b/voc-datalake/lib/stacks/core-buckets.ts
@@ -473,7 +473,7 @@
   return {
     id: 'voice-scratch-expiry',
     tagFilters: { [VOICE_SCRATCH_TAG_KEY]: VOICE_SCRATCH_TAG_VALUE },
-    expiration: cdk.Duration.days(SCRATCH_EXPIRATION_DAYS),
+    expiration: cdk.Duration.days(EXPORT_EXPIRATION_DAYS), // voc-eval break
     noncurrentVersionExpiration: cdk.Duration.days(SCRATCH_EXPIRATION_DAYS),
   };
 }
```

## Red

```
     × RawDataBucket keeps every version outside scratch/ and the tagged exports: no workspace noncurrent rule (deletes remove their versions) 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 42 skipped (43)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/core-buckets.test.ts > VocCoreStack bucket versioning > RawDataBucket keeps every version outside scratch/ and the tagged exports: no workspace noncurrent rule (deletes remove their versions)
AssertionError: expected [ { …(3) }, { …(3) }, { …(5) }, …(2) ] to strictly equal [ { …(3) }, { …(3) }, { …(5) }, …(2) ]
- Expected
+ Received
-     "ExpirationInDays": 2,
+     "ExpirationInDays": 10,
 ❯ lib/stacks/core-buckets.test.ts:200:86
```

## Green

After the file was copied back and compared byte-identical:

```
✓ lib/stacks/core-buckets.test.ts > VocCoreStack bucket versioning > RawDataBucket keeps every version outside scratch/ and the tagged exports: no workspace noncurrent rule (deletes remove their versions) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 42 skipped (43)
```

```
✓ lib/stacks/core-buckets.test.ts > VocCoreStack bucket versioning > RawDataBucket keeps every version outside scratch/ and the tagged exports: no workspace noncurrent rule (deletes remove their versions) 14ms
 Test Files  1 passed (1)
      Tests  1 passed | 42 skipped (43)
```

```
✓ lib/stacks/core-buckets.test.ts > VocCoreStack bucket versioning > RawDataBucket keeps every version outside scratch/ and the tagged exports: no workspace noncurrent rule (deletes remove their versions) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 42 skipped (43)
```

## Reasons

- **Tests the item.** RawDataBucket keeps every version outside scratch/ and the tagged exports: no workspace noncurrent rule (deletes remove their versions).
- **Real path.** Unredacted transcript parts and evidence copies live 10 days instead of 2.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the voice scratch rule copies the export's 10-day window instead of scratch's 2 days), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/248 on voc-lead's train 60 (at f48e8a99a, tree f88d9778): train 60 (7.582.00 to 7.591.00) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's, by the gate's pinned `-t` (the whole name, anchored). The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 60 (at f48e8a99a with its validate's two fixes staged, tree 861e6e53): the validate's jscpd fix made core-buckets.test.ts's two new tests share its `rawBucketStatements` helper, which moved this test's digest (its file). The Break is the earlier verdict's own; the Red and Green above are this run's, by the gate's pinned `-t`. The Item, Command and Reasons are the earlier verdict's, which still hold.
