---
item: 7.627.00
test: voc-datalake/lambda/stream/src/bedrock/answer-text.test.ts::textAnswer (7.627.00) > sends one short metered Converse call with its signal, no temperature, and answers its text
digest: 8dac5ea399bbcafdda0a54defaed115f949dc31339140b7f7237d928ffa1ab25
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/bedrock/answer-text.test.ts -t '^textAnswer \(7\.627\.00\) > sends one short metered Converse call with its signal, no temperature, and answers its text$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (30e8fe5f7 with 7.627.00's first and second parts applied, unstaged: voc-mp-d's items 1 to 4 and the avatars, voc-mp-g's items 2, 7, 6, 3a and 3b and the canvas spec's fix, and voc-mp-e's voice items 4 and 5) at 30e8fe5f733fa6d349793a5936af605babfc3928 (tree fd23de09), the gate's own pinned command. The author's tree was not edited.

## Break

textAnswer sends the metered call without the caller's abort signal. In the scratch tree:

```diff
--- a/voc-datalake/lambda/stream/src/bedrock/answer-text.ts
+++ b/voc-datalake/lambda/stream/src/bedrock/answer-text.ts
@@ -35,1 +35,1 @@
-  return answerText(await meteredConverse(command, undefined, signal));
+  return answerText(await meteredConverse(command, undefined, undefined));
```

## Red

```
 ❯ src/bedrock/answer-text.test.ts (3 tests | 1 failed | 2 skipped) 8ms
   ❯ textAnswer (7.627.00) (2)
     × sends one short metered Converse call with its signal, no temperature, and answers its text 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/bedrock/answer-text.test.ts > textAnswer (7.627.00) > sends one short metered Converse call with its signal, no temperature, and answers its text
AssertionError: expected [ '["fb1"]', …(6) ] to strictly equal [ '["fb1"]', …(6) ]
- Expected
+ Received
-   true,
+   false,
 ❯ src/bedrock/answer-text.test.ts:36:34
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/bedrock/answer-text.test.ts > textAnswer (7.627.00) > sends one short metered Converse call with its signal, no temperature, and answers its text 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/bedrock/answer-text.test.ts > textAnswer (7.627.00) > sends one short metered Converse call with its signal, no temperature, and answers its text 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/bedrock/answer-text.test.ts > textAnswer (7.627.00) > sends one short metered Converse call with its signal, no temperature, and answers its text 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **tests_item**: the test pins one of 7.627.00 (voice personas: the person's language, no tool-shaped captions, the persona's voice and a turn's citations after it)'s rules, the one the break above breaks (textAnswer sends the metered call without the caller's abort signal).
- **real_path**: it drives the product's own code (answer-text.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
