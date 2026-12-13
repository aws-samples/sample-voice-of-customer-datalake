---
item: 7.582.00
test: voc-datalake/lib/stacks/retention-engineering-objects.test.ts::the engineering runs' objects (7.582.00) > names the bucket to the worker with the engineering agents only
digest: b3ad0e37685561ca825e9ae442ae59f06a9152ed83275b59ce43fc639f37e126
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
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

The engineering bucket's erasure, part A (the owner's "Build it first", 2026-12-12; the Mac's answers of 2026-12-13 under the owner's "decide as recommended"; TENETS.md D5): an erasure by email delet…

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/retention-engineering-objects.test.ts -t '^the engineering runs'"'"' objects \(7\.582\.00\) > names the bucket to the worker with the engineering agents only$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake` of a scratch tree whose `voc-datalake` was made equal to ad1817090 with its staged landing fix (the `tree` above), recorded at ad1817090.

## Break

the worker's variable is named ENGINEERING_BUCKET, not the Python's ENGINEERING_WORKSPACE_BUCKET.

```diff
diff --git a/voc-datalake/lib/stacks/retention-engineering-objects.ts b/voc-datalake/lib/stacks/retention-engineering-objects.ts
--- a/voc-datalake/lib/stacks/retention-engineering-objects.ts
+++ b/voc-datalake/lib/stacks/retention-engineering-objects.ts
@@ -23,7 +23,7 @@
 
 /** The worker's variable naming the bucket (engineering_objects.py `BUCKET_ENV`), with it only. */
 export function engineeringObjectEnvironment(bucket: s3.IBucket | undefined): Record<string, string> {
-  return bucket ? { ENGINEERING_WORKSPACE_BUCKET: bucket.bucketName } : {};
+  return bucket ? { ENGINEERING_BUCKET: bucket.bucketName } : {};  // voc-eval break
 }
 
 /**
```

## Red

```
     × names the bucket to the worker with the engineering agents only 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 3 skipped (4)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/retention-engineering-objects.test.ts > the engineering runs' objects (7.582.00) > names the bucket to the worker with the engineering agents only
AssertionError: expected [ +0, +0 ] to strictly equal [ 1, +0 ]
- Expected
+ Received
-   1,
+   0,
 ❯ lib/stacks/retention-engineering-objects.test.ts:72:84
```

The failure is the test's own expectation, shown above.

## Green

After `retention-engineering-objects.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ lib/stacks/retention-engineering-objects.test.ts > the engineering runs' objects (7.582.00) > names the bucket to the worker with the engineering agents only 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ lib/stacks/retention-engineering-objects.test.ts > the engineering runs' objects (7.582.00) > names the bucket to the worker with the engineering agents only 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ lib/stacks/retention-engineering-objects.test.ts > the engineering runs' objects (7.582.00) > names the bucket to the worker with the engineering agents only 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

## Reasons

- **Tests the item.** Names the bucket to the worker with the engineering agents only.
- **Real path.** the worker never sees the bucket, so every erasure reaching an engineering run fails with EngineeringBucketUnset.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the worker's variable is named ENGINEERING_BUCKET, not the Python's ENGINEERING_WORKSPACE_BUCKET), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
