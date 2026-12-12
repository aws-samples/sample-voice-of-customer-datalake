---
item: 7.574.00
test: voc-datalake/lambda/stream/src/plan-step/handler.move.test.ts::the plan step's agents calls after the move > counts an unreadable freeze under the plan step's own service (voc-plan-step)
digest: 8d59cba0cb91b12cc17c889ac1ed6550e1aa30a3a55b880d60d71010669a1c01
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/plan-step/handler.move.test.ts -t '^the plan step'"'"'s agents calls after the move > counts an unreadable freeze under the plan step'"'"'s own service \(voc-plan-step\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose files were made equal to voc-lead's train 55 tree (045d780aa: b9d92a780 with slice D's fix
staged), the gate's own pinned command. The author's tree was not edited.

## Break

The plan step's freeze reader counts an unreadable freeze under the wrong service name instead of its own (voc-plan-step). In the scratch tree:

```diff
--- a/voc-datalake/lambda/stream/src/plan-step/handler.ts
+++ b/voc-datalake/lambda/stream/src/plan-step/handler.ts
@@ -1,1 +1,1 @@
-const FREEZE_METRIC_SERVICE = 'voc-plan-step';
+const FREEZE_METRIC_SERVICE = 'voc-stream'; // voc-eval2 break
```

## Red

```
   → expected [ 'voc-stream' ] to strictly equal [ 'voc-plan-step' ]
 FAIL  src/plan-step/handler.move.test.ts > the plan step's agents calls after the move > counts an unreadable freeze under the plan step's own service (voc-plan-step)
AssertionError: expected [ 'voc-stream' ] to strictly equal [ 'voc-plan-step' ]
- Expected
+ Received
     42|     expect(freezeArgs.map((args) => args[5])).toStrictEqual(['voc-plan…
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ src/plan-step/handler.move.test.ts > the plan step's agents calls after the move > counts an unreadable freeze under the plan step's own service (voc-plan-step) 306ms
Test Files  1 passed (1)
Tests  1 passed | 1 skipped (2)
```

```
✓ src/plan-step/handler.move.test.ts > the plan step's agents calls after the move > counts an unreadable freeze under the plan step's own service (voc-plan-step) 731ms
Test Files  1 passed (1)
Tests  1 passed | 1 skipped (2)
```

```
✓ src/plan-step/handler.move.test.ts > the plan step's agents calls after the move > counts an unreadable freeze under the plan step's own service (voc-plan-step) 278ms
Test Files  1 passed (1)
Tests  1 passed | 1 skipped (2)
```

## Reasons

- **tests_item**: the test pins one of slice D's rules, the one the break above breaks (the plan step's freeze reader counts an unreadable freeze under the wrong service name instead of its own (voc-plan-step).).
- **real_path**: it drives the product's own code (handler.ts) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: expect(freezeArgs.map((args) => args[5])).toStrictEqual(['voc-plan-step']) fails because it now gets ['voc-stream'].
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
