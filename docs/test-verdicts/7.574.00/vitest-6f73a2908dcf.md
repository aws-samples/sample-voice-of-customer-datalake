---
item: 7.574.00
test: voc-datalake/lambda/stream/src/assistant/runtime/deployment-freeze.test.ts::the move (the route split, slice D: lambda/shared/deployment_freeze.py FreezeCache._moved) > tells the move to a reader that only says less: not moved, moved to the mark, frozen, or unknown
digest: 6e180f0a6d596311c61ff184111d5e62ff68b0b672dfc0ccdd799a20736db864
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: b9d92a780
tree: 045d780aac5427655dd56c08b290cf6c5fd4979c
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's slice D (7.574.00, voc-mp-e; docs/multi-workspace.md (e4)): once the deployment has moved into its default workspace (the cut-over's mark), the chat stream answers a run naming no workspace the 409 `workspace_required` and its moved sentences point to default, the stream's and the plan step's agents calls name the workspace, and a deployment token's global MCP call is refused, saying how to make one in default; under M3's hold each answers the retryable freeze, and an unreadable mark never lets a call through.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/runtime/deployment-freeze.test.ts -t '^the move \(the route split, slice D: lambda\/shared\/deployment_freeze\.py FreezeCache\._moved\) > tells the move to a reader that only says less: not moved, moved to the mark, frozen, or unknown$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose files were made equal to voc-lead's train 55 tree (045d780aa: b9d92a780 with slice D's fix
staged), the gate's own pinned command. The author's tree was not edited.

## Break

moveState no longer reports moved: false under the freeze; it passes on the frozen state's missing moved field (undefined). In the scratch tree:

```diff
--- a/voc-datalake/lambda/stream/src/assistant/runtime/deployment-freeze.ts
+++ b/voc-datalake/lambda/stream/src/assistant/runtime/deployment-freeze.ts
@@ -1,1 +1,1 @@
-      return read && { moved: read.frozen ? false : read.moved, marked: read.marked };
+      return read && { moved: read.moved, marked: read.marked }; // voc-eval2 break
```

## Red

```
   → expected { moved: undefined, …(1) } to strictly equal { moved: false, …(1) }
 FAIL  src/assistant/runtime/deployment-freeze.test.ts > the move (the route split, slice D: lambda/shared/deployment_freeze.py FreezeCache._moved) > tells the move to a reader that only says less: not moved, moved to the mark, frozen, or unknown
AssertionError: expected { moved: undefined, …(1) } to strictly equal { moved: false, …(1) }
- Expected
+ Received
    385|     expect(await at({})).toStrictEqual({ moved: false, marked: undefin…
    386|     expect(await at(MOVED_MARK)).toStrictEqual({ moved: true, marked: …
    387|     expect(await at({}, FROZEN, MARK, GUARD)).toStrictEqual({ moved: f…
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ src/assistant/runtime/deployment-freeze.test.ts > the move (the route split, slice D: lambda/shared/deployment_freeze.py FreezeCache._moved) > tells the move to a reader that only says less: not moved, moved to the mark, frozen, or unknown 4ms
Test Files  1 passed (1)
Tests  1 passed | 46 skipped (47)
```

```
✓ src/assistant/runtime/deployment-freeze.test.ts > the move (the route split, slice D: lambda/shared/deployment_freeze.py FreezeCache._moved) > tells the move to a reader that only says less: not moved, moved to the mark, frozen, or unknown 4ms
Test Files  1 passed (1)
Tests  1 passed | 46 skipped (47)
```

```
✓ src/assistant/runtime/deployment-freeze.test.ts > the move (the route split, slice D: lambda/shared/deployment_freeze.py FreezeCache._moved) > tells the move to a reader that only says less: not moved, moved to the mark, frozen, or unknown 4ms
Test Files  1 passed (1)
Tests  1 passed | 46 skipped (47)
```

## Reasons

- **tests_item**: the test pins one of slice D's rules, the one the break above breaks (moveState no longer reports moved: false under the freeze; it passes on the frozen state's missing moved field (undefined).).
- **real_path**: it drives the product's own code (deployment-freeze.ts) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: expect(await at({}, FROZEN, MARK, GUARD)).toStrictEqual({ moved: false, marked: MARKED }) fails because it gets { moved: undefined, marked: MARKED }.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
