---
item: 7.375.00
test: voc-datalake/lib/stacks/memory-agents-stack.test.ts::memory workers (VocProcessingStack) > names its schedules as the migration's dry run counts their deployment skips
digest: c7654e80edd5a0c9a11e1104e688c84c5464c8c4f4599f163fa4124d62fb3684
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 0ed0a38e1
tree: 11802946e7cd315e53cf9590c7c39af2622ad15f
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

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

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
   → expected [ …(3) ] to strictly equal [ …(3) ]
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/memory-agents-stack.test.ts > memory workers (VocProcessingStack) > names its schedules as the migration's dry run counts their deployment skips
AssertionError: expected [ …(3) ] to strictly equal [ …(3) ]
- Expected
+ Received
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ lib/stacks/memory-agents-stack.test.ts > memory workers (VocProcessingStack) > names its schedules as the migration's dry run counts their deployment skips 2ms
Test Files  1 passed (1)
Tests  1 passed | 56 skipped (57)
```

```
✓ lib/stacks/memory-agents-stack.test.ts > memory workers (VocProcessingStack) > names its schedules as the migration's dry run counts their deployment skips 2ms
Test Files  1 passed (1)
Tests  1 passed | 56 skipped (57)
```

```
✓ lib/stacks/memory-agents-stack.test.ts > memory workers (VocProcessingStack) > names its schedules as the migration's dry run counts their deployment skips 2ms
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
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change moved the digest; the test and its Break unchanged; taken for voc-eval (voc-lead's 19:0x: train 37's moved entries are voc-eval3's). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4, voc-lead's carry log): not carried by m3-2-freeze; replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 2dbe9b42 at 0cee5f603 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 0cee5f603 as 7.375.00, taken for voc-eval3/1 (voc-eval's 21:05 and the Mac's 21:06, which gave voc-eval2 the moved CDK vitest): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 11802946 at 0ed0a38e1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
