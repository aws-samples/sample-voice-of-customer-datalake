---
item: 7.528.00
test: voc-datalake/lib/stacks/workspace-delete-worker.test.ts::the voc-workspace-delete job with the engineering agents and -c discardWorkspace > gives the workspace export nothing engineering
digest: 089545e2c4893dcb842307a15123051c8e68b04f6a436e9bbeecc3e6bd1ebff0
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-j/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M4: a discard with the engineering agents on, the owner's decision 4 of 2026-12-09: its own engineering sweep, its IAM scoped to default's engineering data only (tenet 6).

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/workspace-delete-worker.test.ts -t '^the voc-workspace-delete job with the engineering agents and -c discardWorkspace > gives the workspace export nothing engineering$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake` of a scratch tree whose `voc-datalake` was made equal to train 38's frozen tip (the `tree` above), recorded at ecf475a6b. The Break is voc-eval3's from its pre-judge, recorded for it.

## Break

The workspace export is given the discard's engineering grants.

```diff
--- a/voc-datalake/lib/stacks/processing-stack-consolidated.ts
+++ b/voc-datalake/lib/stacks/processing-stack-consolidated.ts
@@ -359,1 +359,1 @@
-      agentsTable: props.agentsTable, radarTable: props.radarTable, rawDataBucket, engineering: engineering.exported,
+      agentsTable: props.agentsTable, radarTable: props.radarTable, rawDataBucket, engineering: engineering.deleted,  // voc-eval2 refit
```

## Red

```
 ❯ lib/stacks/workspace-delete-worker.test.ts (49 tests | 1 failed | 48 skipped) 2802ms
   ❯ the voc-workspace-delete job with the engineering agents and -c discardWorkspace (4)
     × gives the workspace export nothing engineering 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 48 skipped (49)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/workspace-delete-worker.test.ts > the voc-workspace-delete job with the engineering agents and -c discardWorkspace > gives the workspace export nothing engineering
AssertionError: expected { FEEDBACK_TABLE: { …(1) }, …(16) } to not have property "ENGINEERING_TABLE"
- Expected:
+ Received:
 ❯ lib/stacks/workspace-delete-worker.test.ts:617:27
    617|     expect(variables).not.toHaveProperty('ENGINEERING_TABLE');
    618|     expect(variables).not.toHaveProperty('DISCARD_ENGINEERING_WORKSPAC…
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/workspace-delete-worker.test.ts > the voc-workspace-delete job with the engineering agents and -c discardWorkspace > gives the workspace export nothing engineering 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 48 skipped (49)
```

```
 ✓ lib/stacks/workspace-delete-worker.test.ts > the voc-workspace-delete job with the engineering agents and -c discardWorkspace > gives the workspace export nothing engineering 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 48 skipped (49)
```

```
 ✓ lib/stacks/workspace-delete-worker.test.ts > the voc-workspace-delete job with the engineering agents and -c discardWorkspace > gives the workspace export nothing engineering 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 48 skipped (49)
```

## Reasons

- **Tests the item.** Gives the workspace export nothing engineering.
- **Real path.** The real stacks and the flag's reader synthesized (lib/utils/discard-workspace.ts, lib/stacks/workspace-delete-worker.ts, lib/stacks/processing-stack-consolidated.ts), the context and template read as CDK gives them; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the workspace export is given the discard's engineering grants), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.528.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Refitted** by voc-eval2/1 at e25cf6149: the Break above is the earlier one's rule on the code as 7.616.00 left it (the export handed the delete's engineering grants, on the line as it reads now (it gained the Radar table)); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
