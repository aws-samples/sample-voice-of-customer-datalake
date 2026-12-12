---
item: 7.574.00
test: voc-datalake/lambda/stream/src/assistant/runtime/deployment-freeze.test.ts::the move (the route split, slice D: lambda/shared/deployment_freeze.py FreezeCache._moved) > a malformed mark with no freeze is the move to no workspace: logged and counted when the move is asked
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/runtime/deployment-freeze.test.ts -t '^the move \(the route split, slice D: lambda\/shared\/deployment_freeze\.py FreezeCache\._moved\) > a malformed mark with no freeze is the move to no workspace: logged and counted when the move is asked$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose files were made equal to voc-lead's train 55 tree (045d780aa: b9d92a780 with slice D's fix
staged), the gate's own pinned command. The author's tree was not edited.

## Break

With no freeze, a malformed mark is read as not moved instead of as the move to no workspace. In the scratch tree:

```diff
--- a/voc-datalake/lambda/stream/src/assistant/runtime/deployment-freeze.ts
+++ b/voc-datalake/lambda/stream/src/assistant/runtime/deployment-freeze.ts
@@ -1,1 +1,1 @@
-    return error instanceof MalformedMark ? [true, undefined, undefined] : [undefined, undefined, errorName(error)];
+    return error instanceof MalformedMark ? [false, undefined, undefined] : [undefined, undefined, errorName(error)]; // voc-eval2 break
```

## Red

```
   → expected [ undefined, undefined ] to strictly equal [ 'workspace_required', undefined ]
 FAIL  src/assistant/runtime/deployment-freeze.test.ts > the move (the route split, slice D: lambda/shared/deployment_freeze.py FreezeCache._moved) > a malformed mark with no freeze is the move to no workspace: logged and counted when the move is asked
AssertionError: expected [ undefined, undefined ] to strictly equal [ 'workspace_required', undefined ]
- Expected
+ Received
    359|     expect(await freeze.moveState()).toStrictEqual({ moved: true, mark…
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ src/assistant/runtime/deployment-freeze.test.ts > the move (the route split, slice D: lambda/shared/deployment_freeze.py FreezeCache._moved) > a malformed mark with no freeze is the move to no workspace: logged and counted when the move is asked 3ms
Test Files  1 passed (1)
Tests  1 passed | 46 skipped (47)
```

```
✓ src/assistant/runtime/deployment-freeze.test.ts > the move (the route split, slice D: lambda/shared/deployment_freeze.py FreezeCache._moved) > a malformed mark with no freeze is the move to no workspace: logged and counted when the move is asked 3ms
Test Files  1 passed (1)
Tests  1 passed | 46 skipped (47)
```

```
✓ src/assistant/runtime/deployment-freeze.test.ts > the move (the route split, slice D: lambda/shared/deployment_freeze.py FreezeCache._moved) > a malformed mark with no freeze is the move to no workspace: logged and counted when the move is asked 3ms
Test Files  1 passed (1)
Tests  1 passed | 46 skipped (47)
```

## Reasons

- **tests_item**: the test pins one of slice D's rules, the one the break above breaks (with no freeze, a malformed mark is read as not moved instead of as the move to no workspace.).
- **real_path**: it drives the product's own code (deployment-freeze.ts) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: expect([refusalOf(undefined), refusalOf(MARKED)]).toStrictEqual(['workspace_required', undefined]) fails because refusalOf(undefined) gives undefined.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
