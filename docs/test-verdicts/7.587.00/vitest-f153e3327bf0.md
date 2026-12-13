---
item: 7.587.00
test: voc-datalake/lambda/stream/src/voice/store.test.ts::voice store: the scratch objects > reads the session's evidence.json under its prefix, signed for S3 with the path as sent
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/voice/store.test.ts -t '^voice store: the scratch objects > reads the session'"'"'s evidence\.json under its prefix, signed for S3 with the path as sent$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/lambda/stream` of a scratch tree whose `voc-datalake` was made equal to ad1817090 with its staged landing fix (the `tree` above), recorded at ad1817090.

## Break

The old shape's separator is kept, so the key gets a double slash.

```diff
diff --git a/voc-datalake/lambda/stream/src/voice/store.ts b/voc-datalake/lambda/stream/src/voice/store.ts
--- a/voc-datalake/lambda/stream/src/voice/store.ts
+++ b/voc-datalake/lambda/stream/src/voice/store.ts
@@ -182,7 +182,7 @@
       return isScratchPrefix(prefix, sessionId) ? prefix : undefined;
     },
     async loadInput(prefix) {
-      const response = await s3('GetObject', { method: 'GET', url: objectUrl(`${prefix}evidence.json`) });
+      const response = await s3('GetObject', { method: 'GET', url: objectUrl(`${prefix}/evidence.json`) });  // voc-eval break
       const parsed: unknown = JSON.parse(await response.text());
       return parsed;
     },
```

## Red

```
     × reads the session's evidence.json under its prefix, signed for S3 with the path as sent 14ms
 Test Files  1 failed (1)
      Tests  1 failed | 15 skipped (16)
 FAIL  src/voice/store.test.ts > voice store: the scratch objects > reads the session's evidence.json under its prefix, signed for S3 with the path as sent
AssertionError: expected "vi.fn()" to be called with arguments: [ { method: 'GET', …(5) } ]
Received:
-     "url": "https://voc-raw.s3.us-west-2.amazonaws.com/ws/ws_01JCACME0000000000000000A1/scratch/voice/0f8fad5b-d9cb-469f-a165-70867728950e/evidence.json",
+     "url": "https://voc-raw.s3.us-west-2.amazonaws.com/ws/ws_01JCACME0000000000000000A1/scratch/voice/0f8fad5b-d9cb-469f-a165-70867728950e//evidence.json",
 ❯ src/voice/store.test.ts:134:25
```

The failure is the test's own expectation, shown above.

## Green

After `store.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/voice/store.test.ts > voice store: the scratch objects > reads the session's evidence.json under its prefix, signed for S3 with the path as sent 10ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/voice/store.test.ts > voice store: the scratch objects > reads the session's evidence.json under its prefix, signed for S3 with the path as sent 10ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/voice/store.test.ts > voice store: the scratch objects > reads the session's evidence.json under its prefix, signed for S3 with the path as sent 10ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

## Reasons

- **Tests the item.** Reads the session's evidence.json under its prefix, signed for S3 with the path as sent.
- **Real path.** The relay reads <prefix>/evidence.json, a key that does not exist, and every session fails to start.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the old shape's separator is kept, so the key gets a double slash), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
