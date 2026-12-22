---
item: 7.627.00
test: voc-datalake/lambda/stream/src/voice/conversation.test.ts::Conversation > asks for a persona turn's citations after it ends and shows the pack's ones on that turn
digest: 388b17d4a5d3337104c5a48fa7bc7a9c89f4e703d1e3668f718bf212c98bd6c7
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/voice/conversation.test.ts -t '^Conversation > asks for a persona turn'"'"'s citations after it ends and shows the pack'"'"'s ones on that turn$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (30e8fe5f7 with 7.627.00's first and second parts applied, unstaged: voc-mp-d's items 1 to 4 and the avatars, voc-mp-g's items 2, 7, 6, 3a and 3b and the canvas spec's fix, and voc-mp-e's voice items 4 and 5) at 30e8fe5f733fa6d349793a5936af605babfc3928 (tree fd23de09), the gate's own pinned command. The author's tree was not edited.

## Break

A persona turn that ends normally is never sent to the citer, so no citation is asked for or shown. In the scratch tree:

```diff
--- a/voc-datalake/lambda/stream/src/voice/conversation.ts
+++ b/voc-datalake/lambda/stream/src/voice/conversation.ts
@@ -124,1 +124,1 @@
-        this.citeAfter(turn);
+        void turn;
```

## Red

```
 ❯ src/voice/conversation.test.ts (13 tests | 1 failed | 12 skipped) 8ms
   ❯ Conversation (13)
     × asks for a persona turn's citations after it ends and shows the pack's ones on that turn 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 12 skipped (13)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/voice/conversation.test.ts > Conversation > asks for a persona turn's citations after it ends and shows the pack's ones on that turn
AssertionError: expected [ [], [ …(2) ] ] to strictly equal [ …(2) ]
- Expected
+ Received
+   [],
-     "My parcel came very late.",
-   ],
-   [
+       "stage": "final",
+       "text": "My parcel came very late.",
-       "type": "turn_end",
+       "type": "caption",
-       "feedback_ids": [
-         "fb2",
-       ],
+       "role": "assistant",
-       "type": "citation",
+       "type": "turn_end",
 ❯ src/voice/conversation.test.ts:71:41
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/voice/conversation.test.ts > Conversation > asks for a persona turn's citations after it ends and shows the pack's ones on that turn 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 12 skipped (13)
```

```
 ✓ src/voice/conversation.test.ts > Conversation > asks for a persona turn's citations after it ends and shows the pack's ones on that turn 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 12 skipped (13)
```

```
 ✓ src/voice/conversation.test.ts > Conversation > asks for a persona turn's citations after it ends and shows the pack's ones on that turn 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 12 skipped (13)
```

## Reasons

- **tests_item**: the test pins one of 7.627.00 (voice personas: the person's language, no tool-shaped captions, the persona's voice and a turn's citations after it)'s rules, the one the break above breaks (a persona turn that ends normally is never sent to the citer, so no citation is asked for or shown).
- **real_path**: it drives the product's own code (conversation.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
