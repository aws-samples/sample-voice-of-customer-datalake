---
item: 7.574.00
test: voc-datalake/lambda/stream/src/assistant/runtime/deployment-freeze.test.ts::the move (the route split, slice D: lambda/shared/deployment_freeze.py FreezeCache._moved) > a mark that cannot be read with no freeze: a run naming no workspace gets the 503, logged and counted, never kept
digest: 55936ed13a88c5a1ff82fd571baf80c469e437a3f722c1cda8664d2a6acbe6bc
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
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

The route split's slice D (7.574.00, voc-mp-e; docs/multi-workspace.md (e4)): once the deployment has moved into its default workspace (the cut-over's mark), the chat stream answers a run naming no workspace the 409 `workspace_required` and its moved sentences point to default, the stream's and the plan step's agents calls name the workspace, and a deployment token's global MCP call is refused, saying how to make one in default; under M3's hold each answers the retryable freeze, and an unreadable mark never lets a call through.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/runtime/deployment-freeze.test.ts -t '^the move \(the route split, slice D: lambda\/shared\/deployment_freeze\.py FreezeCache\._moved\) > a mark that cannot be read with no freeze: a run naming no workspace gets the 503, logged and counted, never kept$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose files were made equal to voc-lead's train 55 tree (045d780aa: b9d92a780 with slice D's fix
staged), the gate's own pinned command. The author's tree was not edited.

## Break

When the move is unknown, a run naming no workspace goes on instead of getting the retryable 503 ('moving'). In the scratch tree:

```diff
--- a/voc-datalake/lambda/stream/src/assistant/runtime/deployment-freeze.ts
+++ b/voc-datalake/lambda/stream/src/assistant/runtime/deployment-freeze.ts
@@ -1,1 +1,1 @@
-        + 'refused', asked);
-      return 'moving';
+        + 'refused', asked);
+      return undefined; // voc-eval2 break
```

## Red

```
   → expected [ undefined, undefined ] to strictly equal [ undefined, 'moving' ]
 FAIL  src/assistant/runtime/deployment-freeze.test.ts > the move (the route split, slice D: lambda/shared/deployment_freeze.py FreezeCache._moved) > a mark that cannot be read with no freeze: a run naming no workspace gets the 503, logged and counted, never kept
AssertionError: expected [ undefined, undefined ] to strictly equal [ undefined, 'moving' ]
- Expected
+ Received
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ src/assistant/runtime/deployment-freeze.test.ts > the move (the route split, slice D: lambda/shared/deployment_freeze.py FreezeCache._moved) > a mark that cannot be read with no freeze: a run naming no workspace gets the 503, logged and counted, never kept 4ms
Test Files  1 passed (1)
Tests  1 passed | 48 skipped (49)
```

```
✓ src/assistant/runtime/deployment-freeze.test.ts > the move (the route split, slice D: lambda/shared/deployment_freeze.py FreezeCache._moved) > a mark that cannot be read with no freeze: a run naming no workspace gets the 503, logged and counted, never kept 4ms
Test Files  1 passed (1)
Tests  1 passed | 48 skipped (49)
```

```
✓ src/assistant/runtime/deployment-freeze.test.ts > the move (the route split, slice D: lambda/shared/deployment_freeze.py FreezeCache._moved) > a mark that cannot be read with no freeze: a run naming no workspace gets the 503, logged and counted, never kept 4ms
Test Files  1 passed (1)
Tests  1 passed | 48 skipped (49)
```

## Reasons

- **tests_item**: the test pins one of slice D's rules, the one the break above breaks (when the move is unknown, a run naming no workspace goes on instead of getting the retryable 503 ('moving').).
- **real_path**: it drives the product's own code (deployment-freeze.ts) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: expect([refusalOf(MARKED), refusalOf(undefined)]).toStrictEqual([undefined, 'moving']) fails because the second value is undefined.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 018f9f96 at 1538fac19 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
