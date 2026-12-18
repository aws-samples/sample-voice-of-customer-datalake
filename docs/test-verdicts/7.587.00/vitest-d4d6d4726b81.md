---
item: 7.587.00
test: voc-datalake/lib/stacks/core-buckets.test.ts::VocCoreStack raw bucket policy > denies the voice scratch tag on any key outside the two voice scratch prefixes, to everyone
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/core-buckets.test.ts -t '^VocCoreStack raw bucket policy > denies the voice scratch tag on any key outside the two voice scratch prefixes, to everyone$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake` of a scratch tree whose `voc-datalake` was made equal to ad1817090 with its staged landing fix (the `tree` above), recorded at ad1817090.

## Break

The tag deny exempts all of scratch/ and all of ws/ instead of the two voice prefixes. (Refitted at 7.594.00's deploy fix, 4ae05222f, where the code under the old break moved: the same break on the rewritten statement, whose actions line the fix changed: the tag deny exempts all of scratch/ and all of ws/ instead of the two voice prefixes.)

```diff
--- a/voc-datalake/lib/stacks/core-buckets.ts
+++ b/voc-datalake/lib/stacks/core-buckets.ts
@@ -440,2 +440,2 @@
-    actions: ['s3:PutObject', 's3:PutObjectTagging'],
-    notResources: voiceScratch,
+    actions: ['s3:PutObject', 's3:PutObjectTagging'],
+    notResources: [bucket.arnForObjects('scratch/*'), bucket.arnForObjects(`${WORKSPACE_DATA_PREFIX}*`)], // voc-eval2 break
```

## Red

```
 ❯ lib/stacks/core-buckets.test.ts (44 tests | 1 failed | 43 skipped) 640ms
   ❯ VocCoreStack raw bucket policy (10)
     × denies the voice scratch tag on any key outside the two voice scratch prefixes, to everyone 638ms
 Test Files  1 failed (1)
      Tests  1 failed | 43 skipped (44)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/core-buckets.test.ts > VocCoreStack raw bucket policy > denies the voice scratch tag on any key outside the two voice scratch prefixes, to everyone
AssertionError: expected [] to strictly equal [ '/scratch/voice/*', …(1) ]
- Expected
+ Received
- [
-   "/scratch/voice/*",
-   "/ws/ws_??????????????????????????/scratch/voice/*",
- ]
+ []
 ❯ lib/stacks/core-buckets.test.ts:501:48
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/core-buckets.test.ts > VocCoreStack raw bucket policy > denies the voice scratch tag on any key outside the two voice scratch prefixes, to everyone 669ms
 Test Files  1 passed (1)
      Tests  1 passed | 43 skipped (44)
```

```
 ✓ lib/stacks/core-buckets.test.ts > VocCoreStack raw bucket policy > denies the voice scratch tag on any key outside the two voice scratch prefixes, to everyone 662ms
 Test Files  1 passed (1)
      Tests  1 passed | 43 skipped (44)
```

```
 ✓ lib/stacks/core-buckets.test.ts > VocCoreStack raw bucket policy > denies the voice scratch tag on any key outside the two voice scratch prefixes, to everyone 715ms
 Test Files  1 passed (1)
      Tests  1 passed | 43 skipped (44)
```

## Reasons

- **Tests the item.** Denies the voice scratch tag on any key outside the two voice scratch prefixes, to everyone.
- **Real path.** The voice tag can be set on ws/{ws}/raw/ objects, and the 2-day rule then deletes raw customer data (D1).
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the tag deny exempts all of scratch/ and all of ws/ instead of the two voice prefixes), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Re-recorded** by voc-eval2/1 at 4ae05222f as 7.587.00, taken for voc-eval/248 (voc-lead's 16:35, which gave voc-eval2 core-buckets.test.ts's moved 7.587.00 entries at 7.594.00's deploy fix): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 739adfa8 at ab80989d4d0395ad4675c7ef541dc4a7164ec3b7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
