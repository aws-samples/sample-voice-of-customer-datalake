---
item: 7.373.00
test: voc-datalake/lib/stacks/ingestion-stack.test.ts::VocIngestionStack scheduled tick fan-out grants > lets each scheduled role, and no other, GetItem the migration's freeze row, its keys only
digest: 5a52753d4526fa6cca747ff056b18ed718d941cdcce614b705927456d0f4e11c
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: 16f6402a9e84b40c4a311845fcc7de734bc03089
tree: dad8343324350f6ad87a1f957a6a2baf4dd2b221
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The migration's freeze row and the first scheduled job that skips the deployment's branch while it is set (3h-M3s-1, "The scheduled jobs" in quiescence): each plugin's ingestion tick.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/ingestion-stack.test.ts -t '^VocIngestionStack scheduled tick fan-out grants > lets each scheduled role, and no other, GetItem the migration'"'"'s freeze row, its keys only$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

## Break

The ingestor roles get no read of the migration's freeze row.

```diff
diff --git a/voc-datalake/lib/stacks/ingestion-roles.ts b/voc-datalake/lib/stacks/ingestion-roles.ts
--- a/voc-datalake/lib/stacks/ingestion-roles.ts
+++ b/voc-datalake/lib/stacks/ingestion-roles.ts
@@ -322,7 +322,6 @@
     }));
     // The migration's freeze row (base_ingestor.py `run_in_workspace`): the tick skips its deployment-wide run while
     // M3's freeze is set, so it reads that one key, its keys only (lambda/shared/migration_freeze.py).
-    grantMigrationFreezeRead(role, workspacesTable);
     workspacesTable.encryptionKey?.grant(role, 'kms:Decrypt');
     // Built from the NAME: the function depends on this role's policy, so its ARN attribute here would be a cycle.
     grantInvokeByName(this.stack, role, [functionName]);
```

## Red

The recorded break replayed on this tree:

```
 × lib/stacks/ingestion-stack.test.ts > VocIngestionStack scheduled tick fan-out grants > lets each scheduled role, and no other, GetItem the migration's freeze row, its keys only 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 31 skipped (32)
 FAIL  lib/stacks/ingestion-stack.test.ts > VocIngestionStack scheduled tick fan-out grants > lets each scheduled role, and no other, GetItem the migration's freeze row, its keys only
AssertionError: expected [] to strictly equal [ …(2) ]
- Expected
+ Received
```

## Green

Three runs after restoring (byte-equal), one at a time.

```
 ✓ lib/stacks/ingestion-stack.test.ts > VocIngestionStack scheduled tick fan-out grants > lets each scheduled role, and no other, GetItem the migration's freeze row, its keys only 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 31 skipped (32)
```

```
 ✓ lib/stacks/ingestion-stack.test.ts > VocIngestionStack scheduled tick fan-out grants > lets each scheduled role, and no other, GetItem the migration's freeze row, its keys only 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 31 skipped (32)
```

```
 ✓ lib/stacks/ingestion-stack.test.ts > VocIngestionStack scheduled tick fan-out grants > lets each scheduled role, and no other, GetItem the migration's freeze row, its keys only 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 31 skipped (32)
```

## Reasons

- **Tests the item.** Lets each scheduled role, and no other, GetItem the migration's freeze row, its keys only.
- **Real path.** The real CDK stacks synthesised (`lib/stacks/`), the template's IAM statements and rule ids read as deployed; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the ingestor roles get no read of the migration's freeze row), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c): a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change moved the digest; the test and its Break unchanged; taken for voc-eval (voc-lead's 19:0x: train 37's moved entries are voc-eval3's). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
