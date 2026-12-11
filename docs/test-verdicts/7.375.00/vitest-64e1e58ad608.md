---
item: 7.375.00
test: voc-datalake/lib/stacks/memory-agents-stack.test.ts::memory workers (VocProcessingStack) > scanner: reads the migration's freeze row, its keys only (3h-M3s-3)
digest: ce0e4aca2bd7e09019c7bfa20726b9c1592f1e7fc750efa31ded67d54988d1c6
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

The memory scanner and memory retention leave the deployment's sessions and memories while the migration's freeze is set (3h-M3s-3, "The scheduled jobs" in quiescence); each workspace's still go.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/memory-agents-stack.test.ts -t '^memory workers \(VocProcessingStack\) > scanner: reads the migration'"'"'s freeze row, its keys only \(3h-M3s-3\)$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

## Break

The memory scanner's role gets no read of the freeze row.

```diff
diff --git a/voc-datalake/lib/stacks/memory-workers.ts b/voc-datalake/lib/stacks/memory-workers.ts
--- a/voc-datalake/lib/stacks/memory-workers.ts
+++ b/voc-datalake/lib/stacks/memory-workers.ts
@@ -168,7 +168,6 @@
     // The deployment's sessions are left while the migration's freeze is set (scanner `_unless_frozen`): that one
     // row, its keys only. The scheduled scan is recorded first and ended after (scanner `lambda_handler`,
     // shared/scheduled_runs.py): a run row's put in voc-aggregates, nothing else of it.
-    grantMigrationFreezeRead(role, workspacesTable);
     grantScheduledRunRecord(role, aggregatesTable);
     kmsKey.grantEncryptDecrypt(role);
     this.extractQueue.grantSendMessages(role);
```

## Red

The recorded break replayed on this tree:

```
 × lib/stacks/memory-agents-stack.test.ts > memory workers (VocProcessingStack) > scanner: reads the migration's freeze row, its keys only (3h-M3s-3) 10ms
 Test Files  1 failed (1)
      Tests  1 failed | 56 skipped (57)
 FAIL  lib/stacks/memory-agents-stack.test.ts > memory workers (VocProcessingStack) > scanner: reads the migration's freeze row, its keys only (3h-M3s-3)
AssertionError: expected [ Array(1) ] to strictly equal [ { …(2) }, { …(2) } ]
- Expected
+ Received
```

## Green

Three runs after restoring (byte-equal), one at a time.

```
 ✓ lib/stacks/memory-agents-stack.test.ts > memory workers (VocProcessingStack) > scanner: reads the migration's freeze row, its keys only (3h-M3s-3) 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 56 skipped (57)
```

```
 ✓ lib/stacks/memory-agents-stack.test.ts > memory workers (VocProcessingStack) > scanner: reads the migration's freeze row, its keys only (3h-M3s-3) 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 56 skipped (57)
```

```
 ✓ lib/stacks/memory-agents-stack.test.ts > memory workers (VocProcessingStack) > scanner: reads the migration's freeze row, its keys only (3h-M3s-3) 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 56 skipped (57)
```

## Reasons

- **Tests the item.** Scanner: reads the migration's freeze row, its keys only (3h-M3s-3).
- **Real path.** The real CDK stacks synthesised (`lib/stacks/`), the template's IAM statements and rule ids read as deployed; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the memory scanner's role gets no read of the freeze row), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c): a later carry edited this test's chain, which moved its digest, and moved the lines the earlier Break named (7.405.00's scheduled-run grants beside the freeze reads). The Break above is the earlier verdict's own wall, refitted to the lines as they are now; the Red and Green are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change moved the digest; the test and its Break unchanged; taken for voc-eval (voc-lead's 19:0x: train 37's moved entries are voc-eval3's). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4, voc-lead's carry log): not carried by m3-2-freeze; replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
