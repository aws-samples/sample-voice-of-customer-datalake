---
item: 7.594.00
test: voc-datalake/lib/stacks/core-buckets.test.ts::VocCoreStack raw bucket policy > denies the export tag on any key outside a workspace's exports, to everyone
digest: 656d298cd785f9f6c75639b8fd00b14fb36fc329d42bba876cf2f62adfd0c12c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-lead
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

7.594.00's deploy fix (train 60; 7.594.00's first b- deploy was refused by S3 and rolled back): every
`s3:RequestObjectTag*` condition in the raw bucket's policy sits only on PutObject and PutObjectTagging, removing a
tag in the voice scratch is denied in a statement of its own with no condition (`DenyVoiceScratchTagRemoval`), and a
version's tagging is denied in the whole bucket for everyone (`DenyVersionTagging`), so no version tag can put raw
data under an expiry rule (D1).

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/core-buckets.test.ts -t '^VocCoreStack raw bucket policy > denies the export tag on any key outside a workspace'"'"'s exports, to everyone$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch
tree whose files were made equal to voc-lead's 4ae05222f (tree 23ebca9e), the gate's own pinned command. The author's
tree was not edited.

## Break

The export tag's deny no longer names `s3:PutObjectTagging`, so the export tag can be set on an existing raw/ object outside a workspace's exports by a tagging call, putting it under the export rule's expiry (D1). In the scratch tree:

```diff
--- a/voc-datalake/lib/stacks/core-buckets.ts
+++ b/voc-datalake/lib/stacks/core-buckets.ts
@@ -401,2 +401,2 @@
-    actions: ['s3:PutObject', 's3:PutObjectTagging'],
-    notResources: [bucket.arnForObjects(`${WORKSPACE_EXPORTS_PREFIX}*`)],
+    actions: ['s3:PutObject'], // voc-eval2 break
+    notResources: [bucket.arnForObjects(`${WORKSPACE_EXPORTS_PREFIX}*`)],
```

## Red

```
 ❯ lib/stacks/core-buckets.test.ts (44 tests | 1 failed | 43 skipped) 703ms
   ❯ VocCoreStack raw bucket policy (10)
     × denies the export tag on any key outside a workspace's exports, to everyone 701ms
 Test Files  1 failed (1)
      Tests  1 failed | 43 skipped (44)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/core-buckets.test.ts > VocCoreStack raw bucket policy > denies the export tag on any key outside a workspace's exports, to everyone
AssertionError: expected { …(6) } to strictly equal { …(6) }
- Expected
+ Received
-   "Action": [
-     "s3:PutObject",
-     "s3:PutObjectTagging",
-   ],
+   "Action": "s3:PutObject",
 ❯ lib/stacks/core-buckets.test.ts:443:54
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/core-buckets.test.ts > VocCoreStack raw bucket policy > denies the export tag on any key outside a workspace's exports, to everyone 722ms
 Test Files  1 passed (1)
      Tests  1 passed | 43 skipped (44)
```

```
 ✓ lib/stacks/core-buckets.test.ts > VocCoreStack raw bucket policy > denies the export tag on any key outside a workspace's exports, to everyone 671ms
 Test Files  1 passed (1)
      Tests  1 passed | 43 skipped (44)
```

```
 ✓ lib/stacks/core-buckets.test.ts > VocCoreStack raw bucket policy > denies the export tag on any key outside a workspace's exports, to everyone 687ms
 Test Files  1 passed (1)
      Tests  1 passed | 43 skipped (44)
```

## Reasons

- **tests_item**: the test pins the fix's rule the break above breaks.
- **real_path**: it synthesizes VocCoreStack with the product's own construct code and reads the raw bucket's policy
  from the template, as CloudFormation would deploy it.
- **fails_on_break**: with the break above it fails at its own `toStrictEqual` on the statement, whose Action list misses `s3:PutObjectTagging`.
- **not_tautology**: the expected values are the test's own literals (or S3's own rule of which actions take a
  request-tag key); only the product line above changes.
- **stable_3x**: three green runs alone on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test of the CDK suite the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 739adfa8 at ab80989d4d0395ad4675c7ef541dc4a7164ec3b7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
