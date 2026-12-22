---
item: 7.627.00
test: voc-datalake/lambda/stream/src/voice/turn-citations.test.ts::turnCiter (7.627.00) > logs nothing for an answered call whose deadline fires later, only the timeout for an aborted call
digest: 7ba26d50aca0f8f09ba246a4fdcf89ae9af177baffff821440874a7f7853d7ba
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/voice/turn-citations.test.ts -t '^turnCiter \(7\.627\.00\) > logs nothing for an answered call whose deadline fires later, only the timeout for an aborted call$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (30e8fe5f7 with 7.627.00's first and second parts applied, unstaged: voc-mp-d's items 1 to 4 and the avatars, voc-mp-g's items 2, 7, 6, 3a and 3b and the canvas spec's fix, and voc-mp-e's voice items 4 and 5) at 30e8fe5f733fa6d349793a5936af605babfc3928 (tree fd23de09), the gate's own pinned command. The author's tree was not edited.

## Break

A deadline that fires after the call already answered still logs citation_timed_out. In the scratch tree:

```diff
--- a/voc-datalake/lambda/stream/src/voice/turn-citations.ts
+++ b/voc-datalake/lambda/stream/src/voice/turn-citations.ts
@@ -108,1 +108,1 @@
-        if (call.over) return;
+
```

## Red

```
 ❯ src/voice/turn-citations.test.ts (11 tests | 1 failed | 10 skipped) 9ms
   ❯ turnCiter (7.627.00) (8)
     × logs nothing for an answered call whose deadline fires later, only the timeout for an aborted call 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 10 skipped (11)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/voice/turn-citations.test.ts > turnCiter (7.627.00) > logs nothing for an answered call whose deadline fires later, only the timeout for an aborted call
AssertionError: expected [ { …(2) }, { …(2) } ] to strictly equal [ { …(2) } ]
- Expected
+ Received
+   {
+     "session_id": "s-2",
+     "voice": "citation_timed_out",
+   },
 ❯ src/voice/turn-citations.test.ts:105:19
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/voice/turn-citations.test.ts > turnCiter (7.627.00) > logs nothing for an answered call whose deadline fires later, only the timeout for an aborted call 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

```
 ✓ src/voice/turn-citations.test.ts > turnCiter (7.627.00) > logs nothing for an answered call whose deadline fires later, only the timeout for an aborted call 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

```
 ✓ src/voice/turn-citations.test.ts > turnCiter (7.627.00) > logs nothing for an answered call whose deadline fires later, only the timeout for an aborted call 11ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

## Reasons

- **tests_item**: the test pins one of 7.627.00 (voice personas: the person's language, no tool-shaped captions, the persona's voice and a turn's citations after it)'s rules, the one the break above breaks (a deadline that fires after the call already answered still logs citation_timed_out).
- **real_path**: it drives the product's own code (turn-citations.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
