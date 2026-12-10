---
item: 7.528.00
test: voc-datalake/lib/stacks/workspace-delete-worker.test.ts::the voc-workspace-delete job with the engineering agents and -c discardWorkspace > gives the workspace export nothing engineering
digest: 63772b9a162e14149ff47bb598ead43eccf1902764907d40a26c2aeb73b909bb
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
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
diff --git a/voc-datalake/lib/stacks/processing-stack-consolidated.ts b/voc-datalake/lib/stacks/processing-stack-consolidated.ts
--- a/voc-datalake/lib/stacks/processing-stack-consolidated.ts
+++ b/voc-datalake/lib/stacks/processing-stack-consolidated.ts
@@ -356,7 +356,7 @@
       workspacesTable: props.workspacesTable,
       memoryTable: props.memoryTable,
       conversationsTable: props.conversationsTable, projectsTable, jobsTable, participantsTable: props.participantsTable,
-      agentsTable: props.agentsTable, rawDataBucket, engineering: engineering.exported,
+      agentsTable: props.agentsTable, rawDataBucket, engineering: engineering.deleted,  // voc-eval3 break
     });
     // An export's end reaches the admin who started it (lambda/jobs/workspace_export/handler.py, docs/realtime.md).
     grantRealtimePublish(props.realtime, 'jobs', [workspaceExportWorker]);
```

## Red

```
     × gives the workspace export nothing engineering 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 48 skipped (49)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/workspace-delete-worker.test.ts > the voc-workspace-delete job with the engineering agents and -c discardWorkspace > gives the workspace export nothing engineering
AssertionError: expected { FEEDBACK_TABLE: { …(1) }, …(15) } to not have property "ENGINEERING_TABLE"
- Expected:
+ Received:
 ❯ lib/stacks/workspace-delete-worker.test.ts:614:27
```

The failure is the test's own expectation, shown above.

## Green

After `processing-stack-consolidated.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ lib/stacks/workspace-delete-worker.test.ts > the voc-workspace-delete job with the engineering agents and -c discardWorkspace > gives the workspace export nothing engineering 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 48 skipped (49)
```

```
 ✓ lib/stacks/workspace-delete-worker.test.ts > the voc-workspace-delete job with the engineering agents and -c discardWorkspace > gives the workspace export nothing engineering 4ms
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
