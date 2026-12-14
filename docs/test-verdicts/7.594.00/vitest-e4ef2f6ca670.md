---
item: 7.594.00
test: voc-datalake/lib/stacks/core-buckets.test.ts::VocCoreStack raw bucket policy > denies every write in the two voice scratch prefixes without the voice scratch tag, to everyone
digest: 5a40ff3d51e2d4830be5c29bc652c84badf5e4a46d748c64cfd18654dcaaad9e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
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

Train 60 (7.594.00, voc-mp-e's working 7.612.00): the voice scratch's untagged-write deny. `DenyVoiceScratchWithoutItsTag` in
core-buckets.ts refuses, for every principal, a PutObject, PutObjectTagging or PutObjectVersionTagging under
`scratch/voice/` or one workspace's `ws/{ws}/scratch/voice/` without `voc-scratch=voice`, and removing an object's or a
version's tags there, so nothing written there outlives the voice scratch's expiry rule.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/core-buckets.test.ts -t '^VocCoreStack raw bucket policy > denies every write in the two voice scratch prefixes without the voice scratch tag, to everyone$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch
tree whose files were made equal to voc-lead's train 60 tree 861e6e53 (f48e8a99a with the validate's two fixes staged). The
break is the one this test was pre-judged on at voc-mp-e's 389834b0a (working number 7.612.00).

## Break

An untagged PutObject in the voice scratch is let through again: the deny's actions lose `s3:PutObject`, so only the
tag edits are refused, and a writer could put an object there without the tag, out of the expiry rule. In the scratch
tree:

```diff
--- a/voc-datalake/lib/stacks/core-buckets.ts
+++ b/voc-datalake/lib/stacks/core-buckets.ts
@@ -1,1 +1,1 @@
-    actions: ['s3:PutObject', 's3:PutObjectTagging', 's3:PutObjectVersionTagging', 's3:DeleteObjectTagging',
+    actions: ['s3:PutObjectTagging', 's3:PutObjectVersionTagging', 's3:DeleteObjectTagging', // voc-eval2 break
```

## Red

```
   → expected [ { Action: [ …(4) ], …(5) } ] to strictly equal [ { …(6) } ]
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/core-buckets.test.ts > VocCoreStack raw bucket policy > denies every write in the two voice scratch prefixes without the voice scratch tag, to everyone
AssertionError: expected [ { Action: [ …(4) ], …(5) } ] to strictly equal [ { …(6) } ]
- Expected
+ Received
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ lib/stacks/core-buckets.test.ts > VocCoreStack raw bucket policy > denies every write in the two voice scratch prefixes without the voice scratch tag, to everyone 670ms
Test Files  1 passed (1)
Tests  1 passed | 42 skipped (43)
```

```
✓ lib/stacks/core-buckets.test.ts > VocCoreStack raw bucket policy > denies every write in the two voice scratch prefixes without the voice scratch tag, to everyone 662ms
Test Files  1 passed (1)
Tests  1 passed | 42 skipped (43)
```

```
✓ lib/stacks/core-buckets.test.ts > VocCoreStack raw bucket policy > denies every write in the two voice scratch prefixes without the voice scratch tag, to everyone 677ms
Test Files  1 passed (1)
Tests  1 passed | 42 skipped (43)
```

## Reasons

- **tests_item**: the test pins the deny's whole statement: every principal, the five actions, the tag condition and
  the two voice places alone; the break drops the action the rule is mainly about.
- **real_path**: it synthesizes VocCoreStack with the product's own construct code and reads the raw bucket's policy
  from the template, as CloudFormation would deploy it.
- **fails_on_break**: with the break above it fails at its own first `toStrictEqual`, the statement's Action list
  missing `s3:PutObject`.
- **not_tautology**: the expected statement is the test's own literal; only the product line above changes.
- **stable_3x**: three green runs alone on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test of the CDK suite the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 861e6e53 at f48e8a99a: the validate's jscpd fix moved the raw bucket's policy read into the file's `rawBucketStatements` helper (expectations unchanged), which moved the digest; the Break above, applied again, and its Red and Green are that run's.
