---
item: 7.551.00
test: voc-datalake/lambda/stream/src/assistant/runtime/deployment-freeze.test.ts::createDeploymentFreeze > fails closed on a failed read, logs its name only, and reads again next time
digest: b592cb964a8dded92906d1777db27a72bc1ec7baf253f72ae10ed34ab3a06d35
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 0016572fe
tree: 10a609b63fa153e73ed4d3721965ff7a1d40c5fb
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3-2: the cut-over mark's step 1, and step 4's read-only default (docs/multi-workspace.md, "The cut-over mark").

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/runtime/deployment-freeze.test.ts -t '^createDeploymentFreeze > fails closed on a failed read, logs its name only, and reads again next time$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/lambda/stream` of a scratch tree whose `voc-datalake` was made equal to train 47's frozen tip (the `tree` above), with voc-lead's uncommitted landing fix (knip) overlaid, recorded at 0016572fe.

## Break

A failed freeze read is kept as frozen, so the next run is refused without reading again.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/runtime/deployment-freeze.ts b/voc-datalake/lambda/stream/src/assistant/runtime/deployment-freeze.ts
--- a/voc-datalake/lambda/stream/src/assistant/runtime/deployment-freeze.ts
+++ b/voc-datalake/lambda/stream/src/assistant/runtime/deployment-freeze.ts
@@ -189,6 +189,7 @@
       kept.set('freeze', { ...read, at: asked });
       return read;
     } catch (error) {
+      kept.set('freeze', { frozen: true, at: asked } as FreezeState & { at: number });  // voc-eval break
       return failed(failureLine(error), asked);
     }
   }
```

## Red

```
     × fails closed on a failed read, logs its name only, and reads again next time 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 37 skipped (38)
 FAIL  src/assistant/runtime/deployment-freeze.test.ts > createDeploymentFreeze > fails closed on a failed read, logs its name only, and reads again next time
AssertionError: expected [ true, true ] to strictly equal [ true, false ]
- Expected
+ Received
-   false,
+   true,
 ❯ src/assistant/runtime/deployment-freeze.test.ts:101:21
```

The failure is the test's own expectation, shown above.

## Green

After `deployment-freeze.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/runtime/deployment-freeze.test.ts > createDeploymentFreeze > fails closed on a failed read, logs its name only, and reads again next time 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 37 skipped (38)
```

```
 ✓ src/assistant/runtime/deployment-freeze.test.ts > createDeploymentFreeze > fails closed on a failed read, logs its name only, and reads again next time 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 37 skipped (38)
```

```
 ✓ src/assistant/runtime/deployment-freeze.test.ts > createDeploymentFreeze > fails closed on a failed read, logs its name only, and reads again next time 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 37 skipped (38)
```

## Reasons

- **Tests the item.** Fails closed on a failed read, logs its name only, and reads again next time.
- **Real path.** The chat stream's real freeze read (lambda/stream/src/assistant/runtime/deployment-freeze.ts) with its DynamoDB client stubbed at send; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a failed freeze read is kept as frozen, so the next run is refused without reading again), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
