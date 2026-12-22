---
item: 7.627.00
test: voc-datalake/lambda/stream/src/voice/voice-session.test.ts::VoiceSession conversation > waits at its end for a citation call still out, and keeps its answer in the last part (7.627.00)
digest: b9982ab6489c4e44fa0c1fe8abcc5fbc57217e45d7186b377eb6fcc7f29c1957
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: 30e8fe5f733fa6d349793a5936af605babfc3928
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

The owner's items: a persona's avatar retries and says when it could not be made, and the document editor opens as the page alone; and 7.626.00's app store gaps closed.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/voice/voice-session.test.ts -t '^VoiceSession conversation > waits at its end for a citation call still out, and keeps its answer in the last part \(7\.627\.00\)$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (30e8fe5f7 with 7.627.00's first and second parts applied, unstaged: voc-mp-d's items 1 to 4 and the avatars, voc-mp-g's items 2, 7, 6, 3a and 3b and the canvas spec's fix, and voc-mp-e's voice items 4 and 5) at 30e8fe5f733fa6d349793a5936af605babfc3928 (tree fd23de09), the gate's own pinned command. The author's tree was not edited.

## Break

Ending the session no longer waits for a citation call still out, so it ends and writes its last part before the answer lands. In the scratch tree:

```diff
--- a/voc-datalake/lambda/stream/src/voice/voice-session.ts
+++ b/voc-datalake/lambda/stream/src/voice/voice-session.ts
@@ -424,1 +424,1 @@
-      await this.transcript?.settled();
+      await Promise.resolve();
```

## Red

```
 ❯ src/voice/voice-session.test.ts (37 tests | 1 failed | 36 skipped) 19ms
   ❯ VoiceSession conversation (11)
     × waits at its end for a citation call still out, and keeps its answer in the last part (7.627.00) 18ms
 Test Files  1 failed (1)
      Tests  1 failed | 36 skipped (37)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/voice/voice-session.test.ts > VoiceSession conversation > waits at its end for a citation call still out, and keeps its answer in the last part (7.627.00)
AssertionError: expected [ 1, [], 4 ] to strictly equal [ +0, [ 'fb2' ], 4 ]
- Expected
+ Received
-   0,
-   [
-     "fb2",
-   ],
+   1,
+   [],
 ❯ src/voice/voice-session.test.ts:220:41
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/voice/voice-session.test.ts > VoiceSession conversation > waits at its end for a citation call still out, and keeps its answer in the last part (7.627.00) 12ms
 Test Files  1 passed (1)
      Tests  1 passed | 36 skipped (37)
```

```
 ✓ src/voice/voice-session.test.ts > VoiceSession conversation > waits at its end for a citation call still out, and keeps its answer in the last part (7.627.00) 13ms
 Test Files  1 passed (1)
      Tests  1 passed | 36 skipped (37)
```

```
 ✓ src/voice/voice-session.test.ts > VoiceSession conversation > waits at its end for a citation call still out, and keeps its answer in the last part (7.627.00) 12ms
 Test Files  1 passed (1)
      Tests  1 passed | 36 skipped (37)
```

## Reasons

- **tests_item**: the test pins one of 7.627.00 (voice personas: the person's language, no tool-shaped captions, the persona's voice and a turn's citations after it)'s rules, the one the break above breaks (ending the session no longer waits for a citation call still out, so it ends and writes its last part before the answer lands).
- **real_path**: it drives the product's own code (voice-session.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
