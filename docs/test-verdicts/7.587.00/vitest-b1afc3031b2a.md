---
item: 7.587.00
test: voc-datalake/lib/stacks/core-buckets.test.ts::VocCoreStack bucket versioning > RawDataBucket keeps every version outside scratch/ and the tagged exports: no workspace noncurrent rule (deletes remove their versions)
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/core-buckets.test.ts -t '^VocCoreStack bucket versioning > RawDataBucket keeps every version outside scratch\/ and the tagged exports: no workspace noncurrent rule \(deletes remove their versions\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake` of a scratch tree whose `voc-datalake` was made equal to ad1817090 with its staged landing fix (the `tree` above), recorded at ad1817090.

## Break

The voice scratch rule copies the export's 10-day window instead of scratch's 2 days.

```diff
diff --git a/voc-datalake/lib/stacks/core-buckets.ts b/voc-datalake/lib/stacks/core-buckets.ts
--- a/voc-datalake/lib/stacks/core-buckets.ts
+++ b/voc-datalake/lib/stacks/core-buckets.ts
@@ -458,7 +458,7 @@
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
      Tests  1 failed | 41 skipped (42)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/core-buckets.test.ts > VocCoreStack bucket versioning > RawDataBucket keeps every version outside scratch/ and the tagged exports: no workspace noncurrent rule (deletes remove their versions)
AssertionError: expected [ { …(3) }, { …(3) }, { …(5) }, …(2) ] to strictly equal [ { …(3) }, { …(3) }, { …(5) }, …(2) ]
- Expected
+ Received
-     "ExpirationInDays": 2,
+     "ExpirationInDays": 10,
 ❯ lib/stacks/core-buckets.test.ts:200:86
```

The failure is the test's own expectation, shown above.

## Green

After `core-buckets.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ lib/stacks/core-buckets.test.ts > VocCoreStack bucket versioning > RawDataBucket keeps every version outside scratch/ and the tagged exports: no workspace noncurrent rule (deletes remove their versions) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 41 skipped (42)
```

```
 ✓ lib/stacks/core-buckets.test.ts > VocCoreStack bucket versioning > RawDataBucket keeps every version outside scratch/ and the tagged exports: no workspace noncurrent rule (deletes remove their versions) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 41 skipped (42)
```

```
 ✓ lib/stacks/core-buckets.test.ts > VocCoreStack bucket versioning > RawDataBucket keeps every version outside scratch/ and the tagged exports: no workspace noncurrent rule (deletes remove their versions) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 41 skipped (42)
```

## Reasons

- **Tests the item.** RawDataBucket keeps every version outside scratch/ and the tagged exports: no workspace noncurrent rule (deletes remove their versions).
- **Real path.** Unredacted transcript parts and evidence copies live 10 days instead of 2.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the voice scratch rule copies the export's 10-day window instead of scratch's 2 days), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
