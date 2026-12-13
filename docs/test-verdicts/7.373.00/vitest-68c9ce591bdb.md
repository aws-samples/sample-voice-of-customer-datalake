---
item: 7.373.00
test: voc-datalake/lib/stacks/ingestion-stack.test.ts::VocIngestionStack scheduled tick fan-out grants > lets each scheduled role, and no other, GetItem the migration's freeze row, its keys only
digest: 7b3a54cd74b40e32edaac87399a83cf53ac565e8cee99d6918d58ca9b082c9f0
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 0ed0a38e1
tree: 8bd0371ccd1b2d2b7e3ab17291ca82a846992dc3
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

The ingestor roles get no read of the migration's freeze row. (Refitted at train 57, 7.581.00, to the code as route-split slice C1 left it: the same break of the same rule; the freeze grant moved from line 325 to line 329, and the new grantMigrationMarkRead now sits right after it; the comment above it grew by two lines.)

```diff
--- a/voc-datalake/lib/stacks/ingestion-roles.ts
+++ b/voc-datalake/lib/stacks/ingestion-roles.ts
@@ -1,1 +1,1 @@
-    grantMigrationFreezeRead(role, workspacesTable);
+    // grantMigrationFreezeRead(role, workspacesTable); // voc-eval2 break
```

## Red

```
   → expected [] to strictly equal [ …(2) ]
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/ingestion-stack.test.ts > VocIngestionStack scheduled tick fan-out grants > lets each scheduled role, and no other, GetItem the migration's freeze row, its keys only
AssertionError: expected [] to strictly equal [ …(2) ]
- Expected
+ Received
    360|       .toStrictEqual(scheduledIngestors().map((s) => s.roleId).sort(by…
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ lib/stacks/ingestion-stack.test.ts > VocIngestionStack scheduled tick fan-out grants > lets each scheduled role, and no other, GetItem the migration's freeze row, its keys only 4ms
Test Files  1 passed (1)
Tests  1 passed | 31 skipped (32)
```

```
✓ lib/stacks/ingestion-stack.test.ts > VocIngestionStack scheduled tick fan-out grants > lets each scheduled role, and no other, GetItem the migration's freeze row, its keys only 4ms
Test Files  1 passed (1)
Tests  1 passed | 31 skipped (32)
```

```
✓ lib/stacks/ingestion-stack.test.ts > VocIngestionStack scheduled tick fan-out grants > lets each scheduled role, and no other, GetItem the migration's freeze row, its keys only 4ms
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
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4, voc-lead's carry log): not carried by m3-2-freeze; replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 2dbe9b42 at 0cee5f603 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 0cee5f603 as 7.373.00, taken for voc-eval3/1 (voc-eval's 21:05 and the Mac's 21:06, which gave voc-eval2 the moved CDK vitest): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 8bd0371c at 0ed0a38e1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
