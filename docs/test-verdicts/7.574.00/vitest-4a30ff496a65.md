---
item: 7.574.00
test: voc-datalake/lambda/stream/src/handler.test.ts::the move the assistant reads (slice D) > hands the invoker the freeze reader's move: true only once the deployment is known to have moved
digest: 325bfb26668e410dfeb1e81cc2782f564954116a55624aa7bdc3840468aa692b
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/handler.test.ts -t '^the move the assistant reads \(slice D\) > hands the invoker the freeze reader'"'"'s move: true only once the deployment is known to have moved$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose files were made equal to voc-lead's train 55 tree (045d780aa: b9d92a780 with slice D's fix
staged), the gate's own pinned command. The author's tree was not edited.

## Break

The invoker's move reader answers true whenever moved is not explicitly false, so a move that is unknown or unreadable counts as moved. In the scratch tree:

```diff
--- a/voc-datalake/lambda/stream/src/handler.ts
+++ b/voc-datalake/lambda/stream/src/handler.ts
@@ -1,1 +1,1 @@
-setInternalApiMove(async () => (await deploymentFreeze.moveState())?.moved === true);
+setInternalApiMove(async () => (await deploymentFreeze.moveState())?.moved !== false); // voc-eval2 break
```

## Red

```
   → expected [ true, true, true ] to strictly equal [ true, false, false ]
 FAIL  src/handler.test.ts > the move the assistant reads (slice D) > hands the invoker the freeze reader's move: true only once the deployment is known to have moved
AssertionError: expected [ true, true, true ] to strictly equal [ true, false, false ]
- Expected
+ Received
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ src/handler.test.ts > the move the assistant reads (slice D) > hands the invoker the freeze reader's move: true only once the deployment is known to have moved 2ms
Test Files  1 passed (1)
Tests  1 passed | 17 skipped (18)
```

```
✓ src/handler.test.ts > the move the assistant reads (slice D) > hands the invoker the freeze reader's move: true only once the deployment is known to have moved 2ms
Test Files  1 passed (1)
Tests  1 passed | 17 skipped (18)
```

```
✓ src/handler.test.ts > the move the assistant reads (slice D) > hands the invoker the freeze reader's move: true only once the deployment is known to have moved 2ms
Test Files  1 passed (1)
Tests  1 passed | 17 skipped (18)
```

## Reasons

- **tests_item**: the test pins one of slice D's rules, the one the break above breaks (the invoker's move reader answers true whenever moved is not explicitly false, so a move that is unknown or unreadable counts as moved.).
- **real_path**: it drives the product's own code (handler.ts) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: expect([await reader?.(), await reader?.(), await reader?.()]).toStrictEqual([true, false, false]) fails because it now gets [true, true, true].
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
