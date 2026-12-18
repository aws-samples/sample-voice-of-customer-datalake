---
item: 7.378.00
test: voc-datalake/lib/stacks/briefing-worker.test.ts::VocProcessingStack: the brief worker > reads voc-workspaces' migration freeze row only, its keys (3h-M3s-4: the dispatch skips while frozen)
digest: ccf0a8d2dc2f61c40f6d17348d06355af573cc743741d023186fe6533aace66d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: ab80989d4d0395ad4675c7ef541dc4a7164ec3b7
tree: 739adfa8932896736a58025e101c269a2d8b668b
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/briefing-worker.test.ts -t '^VocProcessingStack: the brief worker > reads voc-workspaces'"'"' migration freeze row only, its keys \(3h-M3s-4: the dispatch skips while frozen\)$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

## Break

The brief worker's role gets no read of the migration's freeze row. (Refitted at train 57, 7.581.00, to the code as route-split slice C1 left it: the same break of the same rule; the freeze grant moved to line 129, and grantMigrationMarkRead(role, props.workspacesTable) now sits after it.)

```diff
--- a/voc-datalake/lib/stacks/briefing-worker.ts
+++ b/voc-datalake/lib/stacks/briefing-worker.ts
@@ -129,1 +129,1 @@
-  grantMigrationFreezeRead(role, props.workspacesTable);
+  // grantMigrationFreezeRead(role, props.workspacesTable); // voc-eval2 break
```

## Red

```
 ❯ lib/stacks/briefing-worker.test.ts (10 tests | 1 failed | 9 skipped) 1862ms
   ❯ VocProcessingStack: the brief worker (8)
     × reads voc-workspaces' migration freeze row only, its keys (3h-M3s-4: the dispatch skips while frozen) 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 9 skipped (10)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/briefing-worker.test.ts > VocProcessingStack: the brief worker > reads voc-workspaces' migration freeze row only, its keys (3h-M3s-4: the dispatch skips while frozen)
AssertionError: expected [ { …(2) } ] to strictly equal [ { …(2) }, { …(2) } ]
- Expected
+ Received
-         ],
-       },
-       "ForAllValues:StringLike": {
-         "dynamodb:LeadingKeys": [
-           "MIGRATION#freeze",
-         ],
-       },
-       "Null": {
-         "dynamodb:Attributes": "false",
-       },
-       "StringEqualsIfExists": {
-         "dynamodb:Select": "SPECIFIC_ATTRIBUTES",
-       },
-     },
-   },
-   {
-     "actions": [
-       "dynamodb:GetItem",
-     ],
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/briefing-worker.test.ts > VocProcessingStack: the brief worker > reads voc-workspaces' migration freeze row only, its keys (3h-M3s-4: the dispatch skips while frozen) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

```
 ✓ lib/stacks/briefing-worker.test.ts > VocProcessingStack: the brief worker > reads voc-workspaces' migration freeze row only, its keys (3h-M3s-4: the dispatch skips while frozen) 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

```
 ✓ lib/stacks/briefing-worker.test.ts > VocProcessingStack: the brief worker > reads voc-workspaces' migration freeze row only, its keys (3h-M3s-4: the dispatch skips while frozen) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

## Reasons

- **Tests the item.** Reads voc-workspaces' migration freeze row only, its keys (3h-M3s-4: the dispatch skips while frozen).
- **Real path.** The real CDK stacks synthesised (`lib/stacks/`), the template's IAM statements and rule ids read as deployed; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the brief worker's role gets no read of the migration's freeze row), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c): a later carry edited this test's chain, which moved its digest, and moved the lines the earlier Break named (7.405.00's scheduled-run grants beside the freeze reads). The Break above is the earlier verdict's own wall, refitted to the lines as they are now; the Red and Green are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change moved the digest; the test and its Break unchanged; taken for voc-eval (voc-lead's 19:0x: train 37's moved entries are voc-eval3's). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4, voc-lead's carry log): not carried by m3-2-freeze; replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 at 0cee5f603 as 7.378.00, taken for voc-eval3/1 (voc-eval's 21:05 and the Mac's 21:06, which gave voc-eval2 the moved CDK vitest): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 739adfa8 at ab80989d4d0395ad4675c7ef541dc4a7164ec3b7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
