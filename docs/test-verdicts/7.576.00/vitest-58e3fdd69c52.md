---
item: 7.576.00
test: voc-datalake/lambda/stream/src/assistant/runtime/deployment-freeze.test.ts::the move (the route split, slice D: lambda/shared/deployment_freeze.py FreezeCache._moved) > a malformed mark with no freeze is the move to no workspace: logged and counted once per container, when first recorded
digest: 55936ed13a88c5a1ff82fd571baf80c469e437a3f722c1cda8664d2a6acbe6bc
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 1538fac19
tree: 018f9f964e279801064c592107dfb7b913108014
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

7.575.00's fix (7.576.00, voc-mp-d; the route split's slices A and B, docs/multi-workspace.md (e4)): a malformed cut-over mark whose log raises never changes the answer nor opens a write (the cache keeps the move, then logs through a closed path); a default shared stores' write while the move cannot be told is the retryable 503; the chat stream logs and counts a malformed mark once per container, as the server does.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/runtime/deployment-freeze.test.ts -t '^the move \(the route split, slice D: lambda\/shared\/deployment_freeze\.py FreezeCache\._moved\) > a malformed mark with no freeze is the move to no workspace: logged and counted once per container, when first recorded$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose files were made equal to voc-lead's train 55 tree (018f9f964, 1538fac19), the gate's own pinned command. The author's tree was not edited.

## Break

The removed per-answer log in moveState is put back, so a malformed mark is logged and counted on every moveState answer instead of once per container. In the scratch tree:

```diff
--- a/voc-datalake/lambda/stream/src/assistant/runtime/deployment-freeze.ts
+++ b/voc-datalake/lambda/stream/src/assistant/runtime/deployment-freeze.ts
@@ -1,1 +1,1 @@
-      const read = await state(asked, true);
+      const read = await state(asked, true);
+      if (read?.moved === true && read.marked === undefined) { // voc-eval2 break
+        failed("The cut-over's mark names no workspace (malformed): default is not told, its shared stores' writes " // voc-eval2 break
+          + 'are refused', asked); // voc-eval2 break
+      } // voc-eval2 break
```

## Red

```
   → expected [ 4, 4 ] to strictly equal [ 1, 1 ]
 FAIL  src/assistant/runtime/deployment-freeze.test.ts > the move (the route split, slice D: lambda/shared/deployment_freeze.py FreezeCache._moved) > a malformed mark with no freeze is the move to no workspace: logged and counted once per container, when first recorded
AssertionError: expected [ 4, 4 ] to strictly equal [ 1, 1 ]
- Expected
+ Received
    369|       expect(later).toStrictEqual([undefined, moved, moved, moved]);
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ src/assistant/runtime/deployment-freeze.test.ts > the move (the route split, slice D: lambda/shared/deployment_freeze.py FreezeCache._moved) > a malformed mark with no freeze is the move to no workspace: logged and counted once per container, when first recorded 4ms
Test Files  1 passed (1)
Tests  1 passed | 48 skipped (49)
```

```
✓ src/assistant/runtime/deployment-freeze.test.ts > the move (the route split, slice D: lambda/shared/deployment_freeze.py FreezeCache._moved) > a malformed mark with no freeze is the move to no workspace: logged and counted once per container, when first recorded 4ms
Test Files  1 passed (1)
Tests  1 passed | 48 skipped (49)
```

```
✓ src/assistant/runtime/deployment-freeze.test.ts > the move (the route split, slice D: lambda/shared/deployment_freeze.py FreezeCache._moved) > a malformed mark with no freeze is the move to no workspace: logged and counted once per container, when first recorded 4ms
Test Files  1 passed (1)
Tests  1 passed | 48 skipped (49)
```

## Reasons

- **tests_item**: the test pins one of the fix's rules, the one the break above breaks (the removed per-answer log in moveState is put back, so a malformed mark is logged and counted on every moveState answer instead of once per container.).
- **real_path**: it drives the product's own code (deployment-freeze.ts) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above (the fix's own change put back) it fails at its own assertion: `expect([warn.mock.calls.length, emit.mock.calls.length]).toStrictEqual([1, 1])` fails: each of the three moveState calls logs again, giving [4, 4].
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
