---
item: 7.378.00
test: voc-datalake/lib/stacks/briefing-worker.test.ts::VocProcessingStack: the brief worker > names its schedule as the migration's dry run counts its deployment skip
digest: e99f3035e27e08957c22b5777002cc39c05b1a4d3dc47add06a8ad6bdcb14c8e
verdict: ACCEPT
evaluator: voc-eval/245
author: voc-mp-d/author
sha: 43aa2230c
tree: 04d61e96e75ad613745f44188aa8cc567cdd763e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The brief dispatch queues nobody while the migration's freeze is set (3h-M3s-4, "The scheduled jobs" in quiescence): every brief is the deployment's (a workspace's comes with S10), and the release wa…

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/briefing-worker.test.ts -t '^VocProcessingStack: the brief worker > names its schedule as the migration'"'"'s dry run counts its deployment skip$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose `voc-datalake` was made equal to train 12's frozen tip (the `tree` above), recorded at c59e10e5c.

## Break

The brief dispatch's schedule is named otherwise than M1 reads it.

```diff
diff --git a/voc-datalake/lib/stacks/briefing-worker.ts b/voc-datalake/lib/stacks/briefing-worker.ts
--- a/voc-datalake/lib/stacks/briefing-worker.ts
+++ b/voc-datalake/lib/stacks/briefing-worker.ts
@@ -155,7 +155,7 @@
     maxConcurrency: BRIEFING_MAX_CONCURRENCY,
     reportBatchItemFailures: true,
   }));
-  scheduleWorker(worker, 'DispatchSchedule', fn, uniqueName('voc-briefing-dispatch'),
+  scheduleWorker(worker, 'BriefDispatchSchedule', fn, uniqueName('voc-briefing-dispatch'),
     events.Schedule.rate(cdk.Duration.minutes(15)));
   return fn;
 }
```

## Red

```
     × names its schedule as the migration's dry run counts its deployment skip 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 9 skipped (10)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/briefing-worker.test.ts > VocProcessingStack: the brief worker > names its schedule as the migration's dry run counts its deployment skip
AssertionError: expected [ Array(1) ] to strictly equal [ 'BriefingWorkerDispatchSchedule' ]
- Expected
+ Received
-   "BriefingWorkerDispatchSchedule",
+   "BriefingWorkerBriefDispatchSchedule7E3490F5",
 ❯ lib/stacks/briefing-worker.test.ts:94:8
```

## Green

After the file was copied back and compared byte-identical:

```
✓ lib/stacks/briefing-worker.test.ts > VocProcessingStack: the brief worker > names its schedule as the migration's dry run counts its deployment skip 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

```
✓ lib/stacks/briefing-worker.test.ts > VocProcessingStack: the brief worker > names its schedule as the migration's dry run counts its deployment skip 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

```
✓ lib/stacks/briefing-worker.test.ts > VocProcessingStack: the brief worker > names its schedule as the migration's dry run counts its deployment skip 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

## Reasons

- **Tests the item.** Names its schedule as the migration's dry run counts its deployment skip.
- **Real path.** The real CDK stacks synthesised (`lib/stacks/`), the template's IAM statements and rule ids read as deployed; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the brief dispatch's schedule is named otherwise than M1 reads it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c): a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
