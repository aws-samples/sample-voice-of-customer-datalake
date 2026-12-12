---
item: 7.574.00
test: voc-datalake/lambda/stream/src/plan-step/deployment-shared.test.ts::a plan's automation create from a workspace that still shares the deployment's data > after the move into default, refused with the server's moved sentence, pointing to default
digest: dd1206247b51ccab287762f073601ca89065dd1de4f3f9cd54cf66677b5d99e0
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/plan-step/deployment-shared.test.ts -t '^a plan'"'"'s automation create from a workspace that still shares the deployment'"'"'s data > after the move into default, refused with the server'"'"'s moved sentence, pointing to default$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose files were made equal to voc-lead's train 55 tree (045d780aa: b9d92a780 with slice D's fix
staged), the gate's own pinned command. The author's tree was not edited.

## Break

The plan step swaps the server's sentence for the sentence from before the move, so a refusal after the move no longer points to default. In the scratch tree:

```diff
--- a/voc-datalake/lambda/stream/src/plan-step/deployment-shared.ts
+++ b/voc-datalake/lambda/stream/src/plan-step/deployment-shared.ts
@@ -1,1 +1,1 @@
-  return await deps.sharing.refusalIn(scope.workspace);
+  return (await deps.sharing.refusalIn(scope.workspace)) === undefined ? undefined : SHARED_SENTENCE; // voc-eval2 break
```

## Red

```
   → expected { status: 'failed', …(3) } to strictly equal { status: 'failed', …(3) }
 FAIL  src/plan-step/deployment-shared.test.ts > a plan's automation create from a workspace that still shares the deployment's data > after the move into default, refused with the server's moved sentence, pointing to default
AssertionError: expected { status: 'failed', …(3) } to strictly equal { status: 'failed', …(3) }
- Expected
+ Received
    158|       .toStrictEqual({ status: 'failed', error: SHARED_UNTIL_SWITCHED_…
    159|     expect(w.calls).toStrictEqual([]);
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ src/plan-step/deployment-shared.test.ts > a plan's automation create from a workspace that still shares the deployment's data > after the move into default, refused with the server's moved sentence, pointing to default 8ms
Test Files  1 passed (1)
Tests  1 passed | 23 skipped (24)
```

```
✓ src/plan-step/deployment-shared.test.ts > a plan's automation create from a workspace that still shares the deployment's data > after the move into default, refused with the server's moved sentence, pointing to default 9ms
Test Files  1 passed (1)
Tests  1 passed | 23 skipped (24)
```

```
✓ src/plan-step/deployment-shared.test.ts > a plan's automation create from a workspace that still shares the deployment's data > after the move into default, refused with the server's moved sentence, pointing to default 8ms
Test Files  1 passed (1)
Tests  1 passed | 23 skipped (24)
```

## Reasons

- **tests_item**: the test pins one of slice D's rules, the one the break above breaks (the plan step swaps the server's sentence for the sentence from before the move, so a refusal after the move no longer points to default.).
- **real_path**: it drives the product's own code (deployment-shared.ts) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: expect(await runPlanStep(...)).toStrictEqual({ status: 'failed', error: SHARED_UNTIL_SWITCHED_MOVED, final: true, model_calls: 0 }) fails because error is now SHARED_UNTIL_SWITCHED (the sentence from before the move).
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
