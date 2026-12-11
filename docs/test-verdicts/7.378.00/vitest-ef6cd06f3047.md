---
item: 7.378.00
test: voc-datalake/lib/stacks/briefing-worker.test.ts::VocProcessingStack: the brief worker > names its schedule as the migration's dry run counts its deployment skip
digest: 4674daa3d2ccfc4cb17182ef1d8a78d1ba2643b47e080c7b709e075a1079b761
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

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

The recorded break replayed on this tree:

```
 × lib/stacks/briefing-worker.test.ts > VocProcessingStack: the brief worker > names its schedule as the migration's dry run counts its deployment skip 5ms
 Test Files  1 failed (1)
      Tests  1 failed | 9 skipped (10)
 FAIL  lib/stacks/briefing-worker.test.ts > VocProcessingStack: the brief worker > names its schedule as the migration's dry run counts its deployment skip
AssertionError: expected [ Array(1) ] to strictly equal [ 'BriefingWorkerDispatchSchedule' ]
- Expected
+ Received
```

## Green

Three runs after restoring (byte-equal), one at a time.

```
 ✓ lib/stacks/briefing-worker.test.ts > VocProcessingStack: the brief worker > names its schedule as the migration's dry run counts its deployment skip 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

```
 ✓ lib/stacks/briefing-worker.test.ts > VocProcessingStack: the brief worker > names its schedule as the migration's dry run counts its deployment skip 5ms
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
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change moved the digest; the test and its Break unchanged; taken for voc-eval (voc-lead's 19:0x: train 37's moved entries are voc-eval3's). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4, voc-lead's carry log): not carried by m3-2-freeze; replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
