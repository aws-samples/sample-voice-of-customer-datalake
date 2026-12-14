---
item: 7.587.00
test: voc-datalake/lib/stacks/core-buckets.test.ts::VocCoreStack raw bucket policy > denies a copy of a voice scratch object to a key outside the voice scratch (it would carry the tag)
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/core-buckets.test.ts -t '^VocCoreStack raw bucket policy > denies a copy of a voice scratch object to a key outside the voice scratch \(it would carry the tag\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake` of a scratch tree whose `voc-datalake` was made equal to ad1817090 with its staged landing fix (the `tree` above), recorded at ad1817090.

## Break

The copy deny matches only the plain copy source, not its URL-encoded forms.

```diff
diff --git a/voc-datalake/lib/stacks/core-buckets.ts b/voc-datalake/lib/stacks/core-buckets.ts
--- a/voc-datalake/lib/stacks/core-buckets.ts
+++ b/voc-datalake/lib/stacks/core-buckets.ts
@@ -464,7 +464,7 @@
 
 /** A copy source naming the voice scratch (the deployment's or one workspace's), its `/` as is or URL-encoded. */
 const VOICE_SCRATCH_COPY_SOURCES = [
-  '*scratch/voice/*', '*scratch%2Fvoice%2F*', '*scratch%2fvoice%2f*',
+  '*scratch/voice/*', // voc-eval break
 ];
 
 /** A voice session's scratch objects, by their tag: expired with the rest of scratch/ (SCRATCH_EXPIRATION_DAYS),
```

## Red

```
     × denies a copy of a voice scratch object to a key outside the voice scratch (it would carry the tag) 713ms
 Test Files  1 failed (1)
      Tests  1 failed | 42 skipped (43)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/core-buckets.test.ts > VocCoreStack raw bucket policy > denies a copy of a voice scratch object to a key outside the voice scratch (it would carry the tag)
AssertionError: expected { …(6) } to strictly equal { …(6) }
- Expected
+ Received
-         "*scratch%2Fvoice%2F*",
-         "*scratch%2fvoice%2f*",
 ❯ lib/stacks/core-buckets.test.ts:549:54
```

## Green

After the file was copied back and compared byte-identical:

```
✓ lib/stacks/core-buckets.test.ts > VocCoreStack raw bucket policy > denies a copy of a voice scratch object to a key outside the voice scratch (it would carry the tag) 668ms
 Test Files  1 passed (1)
      Tests  1 passed | 42 skipped (43)
```

```
✓ lib/stacks/core-buckets.test.ts > VocCoreStack raw bucket policy > denies a copy of a voice scratch object to a key outside the voice scratch (it would carry the tag) 664ms
 Test Files  1 passed (1)
      Tests  1 passed | 42 skipped (43)
```

```
✓ lib/stacks/core-buckets.test.ts > VocCoreStack raw bucket policy > denies a copy of a voice scratch object to a key outside the voice scratch (it would carry the tag) 675ms
 Test Files  1 passed (1)
      Tests  1 passed | 42 skipped (43)
```

## Reasons

- **Tests the item.** Denies a copy of a voice scratch object to a key outside the voice scratch (it would carry the tag).
- **Real path.** A copy whose x-amz-copy-source is URL-encoded carries the voice tag (and its 2-day expiry) onto raw/.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the copy deny matches only the plain copy source, not its URL-encoded forms), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/248 on voc-lead's train 60 (at f48e8a99a, tree f88d9778): train 60 (7.582.00 to 7.591.00) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's, by the gate's pinned `-t` (the whole name, anchored). The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 60 (at f48e8a99a with its validate's two fixes staged, tree 861e6e53): the validate's jscpd fix made core-buckets.test.ts's two new tests share its `rawBucketStatements` helper, which moved this test's digest (its file). The Break is the earlier verdict's own; the Red and Green above are this run's, by the gate's pinned `-t`. The Item, Command and Reasons are the earlier verdict's, which still hold.
