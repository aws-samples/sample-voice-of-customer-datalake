---
item: 7.627.00
test: voc-datalake/lambda/stream/src/bedrock/converse-stream.test.ts::the bedrock_usage line (lib/usage-meter.ts: the cost rollup counts the assistant's calls) > a metered Converse call hands its abort signal to the client, and none when it has none
digest: 83722f0582f16cce85edec345eb64d6e5f305652d18599b4e8c356779fb38ca6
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/bedrock/converse-stream.test.ts -t '^the bedrock_usage line \(lib\/usage-meter\.ts: the cost rollup counts the assistant'"'"'s calls\) > a metered Converse call hands its abort signal to the client, and none when it has none$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (30e8fe5f7 with 7.627.00's first and second parts applied, unstaged: voc-mp-d's items 1 to 4 and the avatars, voc-mp-g's items 2, 7, 6, 3a and 3b and the canvas spec's fix, and voc-mp-e's voice items 4 and 5) at 30e8fe5f733fa6d349793a5936af605babfc3928 (tree fd23de09), the gate's own pinned command. The author's tree was not edited.

## Break

A metered Converse call never hands its abort signal to the client, so a bounded citation call can no longer be cancelled. In the scratch tree:

```diff
--- a/voc-datalake/lambda/stream/src/bedrock/converse-stream.ts
+++ b/voc-datalake/lambda/stream/src/bedrock/converse-stream.ts
@@ -204,1 +204,1 @@
-  const output = await getBedrockClient(requestTimeoutMs).send(command, abortSignal ? { abortSignal } : {});
+  const output = await getBedrockClient(requestTimeoutMs).send(command, {});
```

## Red

```
 ❯ src/bedrock/converse-stream.test.ts (26 tests | 1 failed | 25 skipped) 9ms
   ❯ the bedrock_usage line (lib/usage-meter.ts: the cost rollup counts the assistant's calls) (4)
     × a metered Converse call hands its abort signal to the client, and none when it has none 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 25 skipped (26)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/bedrock/converse-stream.test.ts > the bedrock_usage line (lib/usage-meter.ts: the cost rollup counts the assistant's calls) > a metered Converse call hands its abort signal to the client, and none when it has none
AssertionError: expected [ {}, {} ] to strictly equal [ { …(1) }, {} ]
- Expected
+ Received
-   {
-     "abortSignal": AbortSignal {
-       Symbol(kEvents): Map {},
-       Symbol(events.maxEventTargetListeners): 0,
-       Symbol(events.maxEventTargetListenersWarned): false,
-       Symbol(kHandlers): Map {},
-       Symbol(kAborted): false,
-       Symbol(kReason): undefined,
-       Symbol(kComposite): false,
-     },
-   },
+   {},
 ❯ src/bedrock/converse-stream.test.ts:367:66
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/bedrock/converse-stream.test.ts > the bedrock_usage line (lib/usage-meter.ts: the cost rollup counts the assistant's calls) > a metered Converse call hands its abort signal to the client, and none when it has none 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 25 skipped (26)
```

```
 ✓ src/bedrock/converse-stream.test.ts > the bedrock_usage line (lib/usage-meter.ts: the cost rollup counts the assistant's calls) > a metered Converse call hands its abort signal to the client, and none when it has none 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 25 skipped (26)
```

```
 ✓ src/bedrock/converse-stream.test.ts > the bedrock_usage line (lib/usage-meter.ts: the cost rollup counts the assistant's calls) > a metered Converse call hands its abort signal to the client, and none when it has none 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 25 skipped (26)
```

## Reasons

- **tests_item**: the test pins one of 7.627.00 (voice personas: the person's language, no tool-shaped captions, the persona's voice and a turn's citations after it)'s rules, the one the break above breaks (a metered Converse call never hands its abort signal to the client, so a bounded citation call can no longer be cancelled).
- **real_path**: it drives the product's own code (converse-stream.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
