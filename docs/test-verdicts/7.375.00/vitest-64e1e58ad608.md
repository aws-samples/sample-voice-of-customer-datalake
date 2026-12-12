---
item: 7.375.00
test: voc-datalake/lib/stacks/memory-agents-stack.test.ts::memory workers (VocProcessingStack) > scanner: reads the migration's freeze row, its keys only (3h-M3s-3)
digest: 628119f368c319fb7682c4b299f163b7c10a6b127e82caa77f0c16b35804c963
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 0cee5f603
tree: 2dbe9b42f5ba5ab2a27cd0eecf40c5d7b059cf1b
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

```
   → expected [ Array(1) ] to strictly equal [ { …(2) }, { …(2) } ]
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/memory-agents-stack.test.ts > memory workers (VocProcessingStack) > scanner: reads the migration's freeze row, its keys only (3h-M3s-3)
AssertionError: expected [ Array(1) ] to strictly equal [ { …(2) }, { …(2) } ]
- Expected
+ Received
    245|     expect(freezeReads).toStrictEqual([
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ lib/stacks/memory-agents-stack.test.ts > memory workers (VocProcessingStack) > scanner: reads the migration's freeze row, its keys only (3h-M3s-3) 7ms
Test Files  1 passed (1)
Tests  1 passed | 56 skipped (57)
```

```
✓ lib/stacks/memory-agents-stack.test.ts > memory workers (VocProcessingStack) > scanner: reads the migration's freeze row, its keys only (3h-M3s-3) 7ms
Test Files  1 passed (1)
Tests  1 passed | 56 skipped (57)
```

```
✓ lib/stacks/memory-agents-stack.test.ts > memory workers (VocProcessingStack) > scanner: reads the migration's freeze row, its keys only (3h-M3s-3) 7ms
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
- **Judged again** by voc-eval2/1 on tree 2dbe9b42 at 0cee5f603 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 0cee5f603 as 7.375.00, taken for voc-eval3/1 (voc-eval's 21:05 and the Mac's 21:06, which gave voc-eval2 the moved CDK vitest): a later carry edited this test's file or its chain, which moved its digest.
