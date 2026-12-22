---
item: 7.587.00
test: voc-datalake/lambda/stream/src/voice/voice-session.test.ts::VoiceSession conversation > reads its evidence and writes its parts under the scratch prefix activate answered
digest: b9982ab6489c4e44fa0c1fe8abcc5fbc57217e45d7186b377eb6fcc7f29c1957
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 30e8fe5f7
tree: fd23de09fae26c5de7f37d2dd441d35c627b713e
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
@@ -384,7 +384,7 @@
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
     × reads its evidence and writes its parts under the scratch prefix activate answered 16ms
 Test Files  1 failed (1)
      Tests  1 failed | 36 skipped (37)
 FAIL  src/voice/voice-session.test.ts > VoiceSession conversation > reads its evidence and writes its parts under the scratch prefix activate answered
AssertionError: expected [ …(2) ] to strictly equal [ …(2) ]
- Expected
+ Received
-   "ws/ws_01JCACME0000000000000000A1/scratch/voice/0f8fad5b-d9cb-469f-a165-70867728950e/",
+   "scratch/voice/0f8fad5b-d9cb-469f-a165-70867728950e/",
 ❯ src/voice/voice-session.test.ts:259:65
```

## Green

After `voice-session.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/voice/voice-session.test.ts > VoiceSession conversation > reads its evidence and writes its parts under the scratch prefix activate answered 11ms
 Test Files  1 passed (1)
      Tests  1 passed | 36 skipped (37)
```

```
 ✓ src/voice/voice-session.test.ts > VoiceSession conversation > reads its evidence and writes its parts under the scratch prefix activate answered 10ms
 Test Files  1 passed (1)
      Tests  1 passed | 36 skipped (37)
```

```
 ✓ src/voice/voice-session.test.ts > VoiceSession conversation > reads its evidence and writes its parts under the scratch prefix activate answered 10ms
 Test Files  1 passed (1)
      Tests  1 passed | 36 skipped (37)
```

## Reasons

- **Tests the item.** Reads its evidence and writes its parts under the scratch prefix activate answered.
- **Real path.** A workspace session's transcript lands outside ws/{ws}/, out of its delete's reach.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (transcript parts are still written under the deployment's scratch whatever the row names), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/248 on voc-lead's train 7.627.00 (at 30e8fe5f7, tree fd23de09): train 7.627.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
