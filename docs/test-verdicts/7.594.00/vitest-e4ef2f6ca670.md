---
item: 7.594.00
test: voc-datalake/lib/stacks/core-buckets.test.ts::VocCoreStack raw bucket policy > denies every write in the two voice scratch prefixes without the voice scratch tag, to everyone
digest: 7946d1784847f78f2be9eb8564b43310285cd8af8d980fbdcb259bdbfb67a58c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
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
@@ -1,1 +1,1 @@
-    actions: ['s3:PutObject', 's3:PutObjectTagging'],
-    resources: voiceScratch,
+    actions: ['s3:PutObjectTagging'], // voc-eval2 break
+    resources: voiceScratch,
```

## Red

```
   → expected [ { …(6) }, { …(5) } ] to strictly equal [ { …(6) }, { …(5) } ]
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/core-buckets.test.ts > VocCoreStack raw bucket policy > denies every write in the two voice scratch prefixes without the voice scratch tag, to everyone
AssertionError: expected [ { …(6) }, { …(5) } ] to strictly equal [ { …(6) }, { …(5) } ]
- Expected
+ Received
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ lib/stacks/core-buckets.test.ts > VocCoreStack raw bucket policy > denies every write in the two voice scratch prefixes without the voice scratch tag, to everyone 624ms
Test Files  1 passed (1)
Tests  1 passed | 43 skipped (44)
```

```
✓ lib/stacks/core-buckets.test.ts > VocCoreStack raw bucket policy > denies every write in the two voice scratch prefixes without the voice scratch tag, to everyone 628ms
Test Files  1 passed (1)
Tests  1 passed | 43 skipped (44)
```

```
✓ lib/stacks/core-buckets.test.ts > VocCoreStack raw bucket policy > denies every write in the two voice scratch prefixes without the voice scratch tag, to everyone 625ms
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
- **Judged again** by voc-eval2/1 on tree 861e6e53 at f48e8a99a: the validate's jscpd fix moved the raw bucket's policy read into the file's `rawBucketStatements` helper (expectations unchanged), which moved the digest; the Break above, applied again, and its Red and Green are that run's.
- **Judged again** by voc-eval2/1 at 4ae05222f (tree 23ebca9e): 7.594.00's deploy fix rewrote the raw bucket's tag denies, which moved the digest; the Break above is refitted to the new statements, and its Red and Green are that run's.
