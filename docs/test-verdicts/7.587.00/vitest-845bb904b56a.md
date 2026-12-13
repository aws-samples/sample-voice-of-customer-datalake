---
item: 7.587.00
test: voc-datalake/lambda/stream/src/voice/voice-session.test.ts::VoiceSession conversation > reads its evidence and writes its parts under the scratch prefix activate answered
digest: b4b7b11f0ca7bcb259866d83f9872c695d1aae6968aa350a406f1ab6fe5f01d3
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/voice/voice-session.test.ts -t '^VoiceSession conversation > reads its evidence and writes its parts under the scratch prefix activate answered$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/lambda/stream` of a scratch tree whose `voc-datalake` was made equal to ad1817090 with its staged landing fix (the `tree` above), recorded at ad1817090.

## Break

Transcript parts are still written under the deployment's scratch whatever the row names.

```diff
diff --git a/voc-datalake/lambda/stream/src/voice/voice-session.ts b/voc-datalake/lambda/stream/src/voice/voice-session.ts
--- a/voc-datalake/lambda/stream/src/voice/voice-session.ts
+++ b/voc-datalake/lambda/stream/src/voice/voice-session.ts
@@ -369,7 +369,7 @@
     const body = JSON.stringify({ version: 1, session_id: sessionId, part, turns });
     this.writes = this.writes.then(() => this.attempt('transcript_part', async () => {
       // Only after activate answered the prefix (writeParts runs on a live session).
-      if (this.prefix !== undefined) await this.deps.store.writePart(this.prefix, part, body);
+      if (this.prefix !== undefined) await this.deps.store.writePart(`scratch/voice/${sessionId}/`, part, body); // voc-eval break
       await this.deps.store.recordParts(sessionId, part);
     }));
   }
```

## Red

```
     × reads its evidence and writes its parts under the scratch prefix activate answered 14ms
 Test Files  1 failed (1)
      Tests  1 failed | 32 skipped (33)
 FAIL  src/voice/voice-session.test.ts > VoiceSession conversation > reads its evidence and writes its parts under the scratch prefix activate answered
AssertionError: expected [ …(2) ] to strictly equal [ …(2) ]
- Expected
+ Received
-   "ws/ws_01JCACME0000000000000000A1/scratch/voice/0f8fad5b-d9cb-469f-a165-70867728950e/",
+   "scratch/voice/0f8fad5b-d9cb-469f-a165-70867728950e/",
 ❯ src/voice/voice-session.test.ts:195:65
```

The failure is the test's own expectation, shown above.

## Green

After `voice-session.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/voice/voice-session.test.ts > VoiceSession conversation > reads its evidence and writes its parts under the scratch prefix activate answered 10ms
 Test Files  1 passed (1)
      Tests  1 passed | 32 skipped (33)
```

```
 ✓ src/voice/voice-session.test.ts > VoiceSession conversation > reads its evidence and writes its parts under the scratch prefix activate answered 10ms
 Test Files  1 passed (1)
      Tests  1 passed | 32 skipped (33)
```

```
 ✓ src/voice/voice-session.test.ts > VoiceSession conversation > reads its evidence and writes its parts under the scratch prefix activate answered 10ms
 Test Files  1 passed (1)
      Tests  1 passed | 32 skipped (33)
```

## Reasons

- **Tests the item.** Reads its evidence and writes its parts under the scratch prefix activate answered.
- **Real path.** A workspace session's transcript lands outside ws/{ws}/, out of its delete's reach.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (transcript parts are still written under the deployment's scratch whatever the row names), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
