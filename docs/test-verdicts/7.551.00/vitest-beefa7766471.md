---
item: 7.551.00
test: voc-datalake/lambda/stream/src/assistant/runtime/deployment-freeze.test.ts::createDeploymentFreeze > fails closed on a failed read, logs its name only, and reads again next time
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

M3-2: the cut-over mark's step 1, and step 4's read-only default (docs/multi-workspace.md, "The cut-over mark").

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/runtime/deployment-freeze.test.ts -t '^createDeploymentFreeze > fails closed on a failed read, logs its name only, and reads again next time$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/lambda/stream` of a scratch tree whose `voc-datalake` was made equal to train 47's frozen tip (the `tree` above), with voc-lead's uncommitted landing fix (knip) overlaid, recorded at 0016572fe.

## Break

A failed freeze read is kept as frozen, so the next run is refused without reading again. (Refitted at train 55 to the code as slice D and its fix left it: the same break of the same rule; the catch moved to line 252, now returns `quiet ? undefined : failed(...)`, and FreezeState gained marked/guarded, so the kept entry lists them instead of using the old cast.) (Refitted at train 55, 7.576.00, to the code as 7.575.00's fix left it: the same break of the same rule; the try/catch in state() became readState().then(found => found, error => ({ unread: error })) followed by this one-line 'unread' branch, so the kept entry is set inside that branch.)

```diff
--- a/voc-datalake/lambda/stream/src/assistant/runtime/deployment-freeze.ts
+++ b/voc-datalake/lambda/stream/src/assistant/runtime/deployment-freeze.ts
@@ -1,1 +1,1 @@
-    if ('unread' in read) return quiet ? undefined : failed(failureLine(read.unread), asked);
+    if ('unread' in read) {
+      kept.set('freeze', { frozen: true, marked: undefined, guarded: undefined, at: asked });  // voc-eval break
+      return quiet ? undefined : failed(failureLine(read.unread), asked);
+    }
```

## Red

```
   → expected [ true, true ] to strictly equal [ true, false ]
 FAIL  src/assistant/runtime/deployment-freeze.test.ts > createDeploymentFreeze > fails closed on a failed read, logs its name only, and reads again next time
AssertionError: expected [ true, true ] to strictly equal [ true, false ]
- Expected
+ Received
    118|     expect(answers).toStrictEqual([true, false]);
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ src/assistant/runtime/deployment-freeze.test.ts > createDeploymentFreeze > fails closed on a failed read, logs its name only, and reads again next time 3ms
Test Files  1 passed (1)
Tests  1 passed | 48 skipped (49)
```

```
✓ src/assistant/runtime/deployment-freeze.test.ts > createDeploymentFreeze > fails closed on a failed read, logs its name only, and reads again next time 3ms
Test Files  1 passed (1)
Tests  1 passed | 48 skipped (49)
```

```
✓ src/assistant/runtime/deployment-freeze.test.ts > createDeploymentFreeze > fails closed on a failed read, logs its name only, and reads again next time 3ms
Test Files  1 passed (1)
Tests  1 passed | 48 skipped (49)
```

## Reasons

- **Tests the item.** Fails closed on a failed read, logs its name only, and reads again next time.
- **Real path.** The chat stream's real freeze read (lambda/stream/src/assistant/runtime/deployment-freeze.ts) with its DynamoDB client stubbed at send; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a failed freeze read is kept as frozen, so the next run is refused without reading again), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval2/1 on tree 045d780a at b9d92a780 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at b9d92a780 as 7.551.00, taken for voc-eval/248 (voc-lead's 12:11, which gave voc-eval2 7.574.00's moved entries): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 018f9f96 at 1538fac19 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
