---
item: 7.587.00
test: voc-datalake/lambda/stream/src/voice/voice-session.test.ts::VoiceSession start > activates once, opens one stream and says ready with the voice, the limit and the minutes left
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/voice/voice-session.test.ts -t '^VoiceSession start > activates once, opens one stream and says ready with the voice, the limit and the minutes left$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/lambda/stream` of a scratch tree whose `voc-datalake` was made equal to ad1817090 with its staged landing fix (the `tree` above), recorded at ad1817090.

## Break

The session loads its input by session id, as before the move, not by the prefix activate answered.

```diff
diff --git a/voc-datalake/lambda/stream/src/voice/voice-session.ts b/voc-datalake/lambda/stream/src/voice/voice-session.ts
--- a/voc-datalake/lambda/stream/src/voice/voice-session.ts
+++ b/voc-datalake/lambda/stream/src/voice/voice-session.ts
@@ -184,7 +184,7 @@
       if (this.prefix === undefined) return refused;
       this.activated = true;
       this.startedAt = this.deps.clock.now();
-      const input = parseSessionInput(await this.deps.store.loadInput(this.prefix), sessionId, scope);
+      const input = parseSessionInput(await this.deps.store.loadInput(sessionId), sessionId, scope); // voc-eval break
       if (input === undefined) return refused;
       if (this.endRequested()) return undefined;
       this.begin(input);
```

## Red

```
     × activates once, opens one stream and says ready with the voice, the limit and the minutes left 12ms
 Test Files  1 failed (1)
      Tests  1 failed | 32 skipped (33)
 FAIL  src/voice/voice-session.test.ts > VoiceSession start > activates once, opens one stream and says ready with the voice, the limit and the minutes left
AssertionError: expected [ …(2) ] to strictly equal [ …(2) ]
- Expected
+ Received
-   "loadInput:scratch/voice/0f8fad5b-d9cb-469f-a165-70867728950e/",
+   "loadInput:0f8fad5b-d9cb-469f-a165-70867728950e",
 ❯ src/voice/voice-session.test.ts:61:41
```

The failure is the test's own expectation, shown above.

## Green

After `voice-session.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/voice/voice-session.test.ts > VoiceSession start > activates once, opens one stream and says ready with the voice, the limit and the minutes left 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 32 skipped (33)
```

```
 ✓ src/voice/voice-session.test.ts > VoiceSession start > activates once, opens one stream and says ready with the voice, the limit and the minutes left 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 32 skipped (33)
```

```
 ✓ src/voice/voice-session.test.ts > VoiceSession start > activates once, opens one stream and says ready with the voice, the limit and the minutes left 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 32 skipped (33)
```

## Reasons

- **Tests the item.** Activates once, opens one stream and says ready with the voice, the limit and the minutes left.
- **Real path.** The relay reads a key that is not the evidence's and no session starts.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the session loads its input by session id, as before the move, not by the prefix activate answered), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
