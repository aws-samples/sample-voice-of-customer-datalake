---
item: 7.375.00
test: voc-datalake/lib/stacks/memory-agents-stack.test.ts::memory workers (VocProcessingStack) > names its schedules as the migration's dry run counts their deployment skips
digest: 35a910b6cf3a7b0dcf0d465713f5e9e53a92526fb5c52a133e7e6ced7d5836f4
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

The memory scanner and memory retention leave the deployment's sessions and memories while the migration's freeze is set (3h-M3s-3, "The scheduled jobs" in quiescence); each workspace's still go.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/memory-agents-stack.test.ts -t '^memory workers \(VocProcessingStack\) > names its schedules as the migration'"'"'s dry run counts their deployment skips$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose `voc-datalake` was made equal to train 12's frozen tip (the `tree` above), recorded at c59e10e5c; re-recorded, train 12's heartbeat test beside these having moved the file's digest.

## Break

The memory scanner's schedule is named otherwise than M1 reads it.

```diff
diff --git a/voc-datalake/lib/stacks/memory-workers.ts b/voc-datalake/lib/stacks/memory-workers.ts
--- a/voc-datalake/lib/stacks/memory-workers.ts
+++ b/voc-datalake/lib/stacks/memory-workers.ts
@@ -191,7 +191,7 @@
         ...workspaceEnv,
       },
     });
-    scheduleWorker(this, 'MemoryScannerSchedule', fn, uniqueName('voc-memory-scanner-schedule'),
+    scheduleWorker(this, 'MemoryScanSchedule', fn, uniqueName('voc-memory-scanner-schedule'),
       events.Schedule.rate(cdk.Duration.minutes(15)));
   }
 
```

## Red

```
     × names its schedules as the migration's dry run counts their deployment skips 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 56 skipped (57)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/memory-agents-stack.test.ts > memory workers (VocProcessingStack) > names its schedules as the migration's dry run counts their deployment skips
AssertionError: expected [ …(3) ] to strictly equal [ …(3) ]
- Expected
+ Received
-   "MemoryWorkersMemoryScannerSchedule",
+   "MemoryWorkersMemoryScanScheduleEA6228CB",
 ❯ lib/stacks/memory-agents-stack.test.ts:272:73
```

## Green

After the file was copied back and compared byte-identical:

```
✓ lib/stacks/memory-agents-stack.test.ts > memory workers (VocProcessingStack) > names its schedules as the migration's dry run counts their deployment skips 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 56 skipped (57)
```

```
✓ lib/stacks/memory-agents-stack.test.ts > memory workers (VocProcessingStack) > names its schedules as the migration's dry run counts their deployment skips 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 56 skipped (57)
```

```
✓ lib/stacks/memory-agents-stack.test.ts > memory workers (VocProcessingStack) > names its schedules as the migration's dry run counts their deployment skips 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 56 skipped (57)
```

## Reasons

- **Tests the item.** Names its schedules as the migration's dry run counts their deployment skips.
- **Real path.** The real CDK stacks synthesised (`lib/stacks/`), the template's IAM statements and rule ids read as deployed; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the memory scanner's schedule is named otherwise than M1 reads it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c): a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
