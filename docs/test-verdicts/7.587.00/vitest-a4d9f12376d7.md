---
item: 7.587.00
test: voc-datalake/lib/stacks/voice-relay.test.ts::voice personas on: the relay > writes a transcript part only with the voice scratch tag, and no other tag
digest: f68f596d1537cb0390d8e47e305e52329c15c23ce56e6d0eb7255d485d190f54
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/voice-relay.test.ts -t '^voice personas on: the relay > writes a transcript part only with the voice scratch tag, and no other tag$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake` of a scratch tree whose `voc-datalake` was made equal to ad1817090 with its staged landing fix (the `tree` above), recorded at ad1817090.

## Break

The write grant no longer limits the request's tag keys to voc-scratch.

```diff
diff --git a/voc-datalake/lib/stacks/voice-relay.ts b/voc-datalake/lib/stacks/voice-relay.ts
--- a/voc-datalake/lib/stacks/voice-relay.ts
+++ b/voc-datalake/lib/stacks/voice-relay.ts
@@ -175,7 +175,7 @@
       sid: 'WriteTheTranscript', actions: ['s3:PutObject', 's3:PutObjectTagging'], resources: transcript,
       conditions: {
         StringEquals: { [`s3:RequestObjectTag/${VOICE_SCRATCH_TAG_KEY}`]: VOICE_SCRATCH_TAG_VALUE },
-        'ForAllValues:StringEquals': { 's3:RequestObjectTagKeys': [VOICE_SCRATCH_TAG_KEY] },
+        // voc-eval break: no check of the other tags
       },
     }));
     grantKeyThrough(role, props.kmsKey, ['dynamodb', 's3']);
```

## Red

```
     × writes a transcript part only with the voice scratch tag, and no other tag 4ms
 Test Files  1 failed (1)
      Tests  1 failed | 21 skipped (22)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/voice-relay.test.ts > voice personas on: the relay > writes a transcript part only with the voice scratch tag, and no other tag
AssertionError: expected { StringEquals: { …(1) } } to strictly equal { StringEquals: { …(1) }, …(1) }
- Expected
+ Received
-   "ForAllValues:StringEquals": {
-     "s3:RequestObjectTagKeys": [
-       "voc-scratch",
-     ],
-   },
 ❯ lib/stacks/voice-relay.test.ts:208:30
```

The failure is the test's own expectation, shown above.

## Green

After `voice-relay.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ lib/stacks/voice-relay.test.ts > voice personas on: the relay > writes a transcript part only with the voice scratch tag, and no other tag 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 21 skipped (22)
```

```
 ✓ lib/stacks/voice-relay.test.ts > voice personas on: the relay > writes a transcript part only with the voice scratch tag, and no other tag 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 21 skipped (22)
```

```
 ✓ lib/stacks/voice-relay.test.ts > voice personas on: the relay > writes a transcript part only with the voice scratch tag, and no other tag 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 21 skipped (22)
```

## Reasons

- **Tests the item.** Writes a transcript part only with the voice scratch tag, and no other tag.
- **Real path.** The relay can put parts with extra tags (for example voc-export=true, which another rule matches).
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the write grant no longer limits the request's tag keys to voc-scratch), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
