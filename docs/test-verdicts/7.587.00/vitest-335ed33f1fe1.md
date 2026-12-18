---
item: 7.587.00
test: voc-datalake/lib/stacks/core-buckets.test.ts::VocCoreStack bucket versioning > every expiring rule is a prefix rule, the export tag rule or the voice scratch tag rule, never a tag rule of any other tag
digest: 656d298cd785f9f6c75639b8fd00b14fb36fc329d42bba876cf2f62adfd0c12c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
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
@@ -498,7 +498,7 @@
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
 ❯ lib/stacks/core-buckets.test.ts (44 tests | 1 failed | 43 skipped) 659ms
   ❯ VocCoreStack bucket versioning (15)
     × every expiring rule is a prefix rule, the export tag rule or the voice scratch tag rule, never a tag rule of any other tag 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 43 skipped (44)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/core-buckets.test.ts > VocCoreStack bucket versioning > every expiring rule is a prefix rule, the export tag rule or the voice scratch tag rule, never a tag rule of any other tag
AssertionError: expected [ Array(2) ] to strictly equal [ { Id: 'export-expiry', …(4) }, …(1) ]
- Expected
+ Received
+     "Prefix": "ws/",
 ❯ lib/stacks/core-buckets.test.ts:216:20
    217|     expect(tagged.every((rule) => !('Prefix' in rule))).toBe(true);
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/core-buckets.test.ts > VocCoreStack bucket versioning > every expiring rule is a prefix rule, the export tag rule or the voice scratch tag rule, never a tag rule of any other tag 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 43 skipped (44)
```

```
 ✓ lib/stacks/core-buckets.test.ts > VocCoreStack bucket versioning > every expiring rule is a prefix rule, the export tag rule or the voice scratch tag rule, never a tag rule of any other tag 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 43 skipped (44)
```

```
 ✓ lib/stacks/core-buckets.test.ts > VocCoreStack bucket versioning > every expiring rule is a prefix rule, the export tag rule or the voice scratch tag rule, never a tag rule of any other tag 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 43 skipped (44)
```

## Reasons

- **Tests the item.** Every expiring rule is a prefix rule, the export tag rule or the voice scratch tag rule, never a tag rule of any other tag.
- **Real path.** A rule on ws/ sits over every workspace's raw/ and silver/, kept off them only by the tag.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the voice scratch rule gets a ws/ prefix next to its tag filter), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Re-recorded** by voc-eval2/1 at 4ae05222f as 7.587.00, taken for voc-eval/248 (voc-lead's 16:35, which gave voc-eval2 core-buckets.test.ts's moved 7.587.00 entries at 7.594.00's deploy fix): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 739adfa8 at ab80989d4d0395ad4675c7ef541dc4a7164ec3b7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
