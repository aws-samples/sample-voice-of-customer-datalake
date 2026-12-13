---
item: 7.587.00
test: voc-datalake/lambda/stream/src/voice/store.test.ts::voice store: the scratch objects > writes a transcript part once (If-None-Match) under its prefix, numbered in four digits, tagged for the scratch expiry
digest: aa723540502c0ae99ed7900176fc0c046bc2afa6a13d465836b12b596de20998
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/voice/store.test.ts -t '^voice store: the scratch objects > writes a transcript part once \(If-None-Match\) under its prefix, numbered in four digits, tagged for the scratch expiry$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/lambda/stream` of a scratch tree whose `voc-datalake` was made equal to ad1817090 with its staged landing fix (the `tree` above), recorded at ad1817090.

## Break

The transcript part is written without the voc-scratch=voice tag.

```diff
diff --git a/voc-datalake/lambda/stream/src/voice/store.ts b/voc-datalake/lambda/stream/src/voice/store.ts
--- a/voc-datalake/lambda/stream/src/voice/store.ts
+++ b/voc-datalake/lambda/stream/src/voice/store.ts
@@ -190,7 +190,7 @@
       const key = `${prefix}transcript/part-${String(part).padStart(4, '0')}.json`;
       await s3('PutObject', {
         method: 'PUT', url: objectUrl(key), body,
-        headers: { 'content-type': 'application/json', 'if-none-match': '*', 'x-amz-tagging': SCRATCH_TAGGING },
+        headers: { 'content-type': 'application/json', 'if-none-match': '*' }, // voc-eval break
       });
     },
     recordParts: (sessionId, parts) => existing({
```

## Red

```
     × writes a transcript part once (If-None-Match) under its prefix, numbered in four digits, tagged for the scratch expiry 13ms
 Test Files  1 failed (1)
      Tests  1 failed | 15 skipped (16)
 FAIL  src/voice/store.test.ts > voice store: the scratch objects > writes a transcript part once (If-None-Match) under its prefix, numbered in four digits, tagged for the scratch expiry
AssertionError: expected "vi.fn()" to be called with arguments: [ ObjectContaining{…} ]
Received:
-   ObjectContaining {
+   {
-       "x-amz-tagging": "voc-scratch=voice",
+     "region": "us-west-2",
+     "service": "s3",
+     "timeoutMs": 10000,
+     "uriEscapePath": false,
 ❯ src/voice/store.test.ts:143:25
```

The failure is the test's own expectation, shown above.

## Green

After `store.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/voice/store.test.ts > voice store: the scratch objects > writes a transcript part once (If-None-Match) under its prefix, numbered in four digits, tagged for the scratch expiry 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/voice/store.test.ts > voice store: the scratch objects > writes a transcript part once (If-None-Match) under its prefix, numbered in four digits, tagged for the scratch expiry 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/voice/store.test.ts > voice store: the scratch objects > writes a transcript part once (If-None-Match) under its prefix, numbered in four digits, tagged for the scratch expiry 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

## Reasons

- **Tests the item.** Writes a transcript part once (If-None-Match) under its prefix, numbered in four digits, tagged for the scratch expiry.
- **Real path.** A workspace's parts match no lifecycle rule and never expire (and the bucket policy refuses them).
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the transcript part is written without the voc-scratch=voice tag), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
