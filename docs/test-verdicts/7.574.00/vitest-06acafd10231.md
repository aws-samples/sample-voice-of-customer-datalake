---
item: 7.574.00
test: voc-datalake/lib/stacks/plan-runtime.test.ts::voc-plan-step (VocProcessingStack) > reads the move into default (slice D): the freeze row, the mark and the guard, each one GetItem of its own row
digest: 65abe8e9cda75e30a9bc89e7bb00eda5d413480bea4ab98fe731c6ebb510cdbd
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/plan-runtime.test.ts -t '^voc-plan-step \(VocProcessingStack\) > reads the move into default \(slice D\): the freeze row, the mark and the guard, each one GetItem of its own row$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose files were made equal to voc-lead's train 55 tree (045d780aa: b9d92a780 with slice D's fix
staged), the gate's own pinned command. The author's tree was not edited.

## Break

The plan-step role is no longer given the move's reads (the freeze row, the cut-over mark and the default slug's guard GetItems). In the scratch tree:

```diff
--- a/voc-datalake/lib/stacks/plan-step-lambda.ts
+++ b/voc-datalake/lib/stacks/plan-step-lambda.ts
@@ -1,1 +1,1 @@
-  grantFreezeRefusalReads(role, workspacesTable);
+  // grantFreezeRefusalReads(role, workspacesTable); // voc-eval2 break
```

## Red

```
   → expected [ [], [], [] ] to strictly equal [ …(3) ]
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/plan-runtime.test.ts > voc-plan-step (VocProcessingStack) > reads the move into default (slice D): the freeze row, the mark and the guard, each one GetItem of its own row
AssertionError: expected [ [], [], [] ] to strictly equal [ …(3) ]
- Expected
+ Received
    151|         .toStrictEqual([
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ lib/stacks/plan-runtime.test.ts > voc-plan-step (VocProcessingStack) > reads the move into default (slice D): the freeze row, the mark and the guard, each one GetItem of its own row 3ms
Test Files  1 passed (1)
Tests  1 passed | 12 skipped (13)
```

```
✓ lib/stacks/plan-runtime.test.ts > voc-plan-step (VocProcessingStack) > reads the move into default (slice D): the freeze row, the mark and the guard, each one GetItem of its own row 3ms
Test Files  1 passed (1)
Tests  1 passed | 12 skipped (13)
```

```
✓ lib/stacks/plan-runtime.test.ts > voc-plan-step (VocProcessingStack) > reads the move into default (slice D): the freeze row, the mark and the guard, each one GetItem of its own row 3ms
Test Files  1 passed (1)
Tests  1 passed | 12 skipped (13)
```

## Reasons

- **tests_item**: the test pins one of slice D's rules, the one the break above breaks (the plan-step role is no longer given the move's reads (the freeze row, the cut-over mark and the default slug's guard GetItems).).
- **real_path**: it drives the product's own code (plan-step-lambda.ts) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: expect(moveReads.map(...)).toStrictEqual([[['dynamodb:GetItem', ['pk','sk']]], [['dynamodb:GetItem', ['pk','sk','migrated_to']]], [['dynamodb:GetItem', ['pk','sk','workspace_id']]]]) fails because each partition's list is now empty ([[],[],[]]). Synth still succeeds.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
