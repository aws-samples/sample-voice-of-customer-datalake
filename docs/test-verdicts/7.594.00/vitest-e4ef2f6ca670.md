---
item: 7.594.00
test: voc-datalake/lib/stacks/core-buckets.test.ts::VocCoreStack raw bucket policy > denies every write in the two voice scratch prefixes without the voice scratch tag, to everyone
digest: 656d298cd785f9f6c75639b8fd00b14fb36fc329d42bba876cf2f62adfd0c12c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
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

Train 60 (7.594.00, voc-mp-e's working 7.612.00): the voice scratch's untagged-write deny. `DenyVoiceScratchWithoutItsTag` in
core-buckets.ts refuses, for every principal, a PutObject, PutObjectTagging or PutObjectVersionTagging under
`scratch/voice/` or one workspace's `ws/{ws}/scratch/voice/` without `voc-scratch=voice`, and removing an object's or a
version's tags there, so nothing written there outlives the voice scratch's expiry rule.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/core-buckets.test.ts -t '^VocCoreStack raw bucket policy > denies every write in the two voice scratch prefixes without the voice scratch tag, to everyone$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch
tree whose files were made equal to voc-lead's 4ae05222f (tree 23ebca9e), 7.594.00's deploy fix. The
break is the one this test was pre-judged on at voc-mp-e's 389834b0a (working number 7.612.00).

## Break

An untagged PutObject in the voice scratch is let through again: `DenyVoiceScratchWithoutItsTag` loses `s3:PutObject`, so a writer could put an object there without the tag, out of the expiry rule. (Refitted at 7.594.00's deploy fix, 4ae05222f, which rewrote these statements.) In the scratch tree:

```diff
--- a/voc-datalake/lib/stacks/core-buckets.ts
+++ b/voc-datalake/lib/stacks/core-buckets.ts
@@ -455,2 +455,2 @@
-    actions: ['s3:PutObject', 's3:PutObjectTagging'],
-    resources: voiceScratch,
+    actions: ['s3:PutObjectTagging'], // voc-eval2 break
+    resources: voiceScratch,
```

## Red

```
 ❯ lib/stacks/core-buckets.test.ts (44 tests | 1 failed | 43 skipped) 678ms
   ❯ VocCoreStack raw bucket policy (10)
     × denies every write in the two voice scratch prefixes without the voice scratch tag, to everyone 676ms
 Test Files  1 failed (1)
      Tests  1 failed | 43 skipped (44)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/core-buckets.test.ts > VocCoreStack raw bucket policy > denies every write in the two voice scratch prefixes without the voice scratch tag, to everyone
AssertionError: expected [ { …(6) }, { …(5) } ] to strictly equal [ { …(6) }, { …(5) } ]
- Expected
+ Received
-     "Action": [
-       "s3:PutObject",
-       "s3:PutObjectTagging",
-     ],
+     "Action": "s3:PutObjectTagging",
 ❯ lib/stacks/core-buckets.test.ts:541:84
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/core-buckets.test.ts > VocCoreStack raw bucket policy > denies every write in the two voice scratch prefixes without the voice scratch tag, to everyone 698ms
 Test Files  1 passed (1)
      Tests  1 passed | 43 skipped (44)
```

```
 ✓ lib/stacks/core-buckets.test.ts > VocCoreStack raw bucket policy > denies every write in the two voice scratch prefixes without the voice scratch tag, to everyone 683ms
 Test Files  1 passed (1)
      Tests  1 passed | 43 skipped (44)
```

```
 ✓ lib/stacks/core-buckets.test.ts > VocCoreStack raw bucket policy > denies every write in the two voice scratch prefixes without the voice scratch tag, to everyone 685ms
 Test Files  1 passed (1)
      Tests  1 passed | 43 skipped (44)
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
- **Judged again** by voc-eval2/1 on tree 739adfa8 at ab80989d4d0395ad4675c7ef541dc4a7164ec3b7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
