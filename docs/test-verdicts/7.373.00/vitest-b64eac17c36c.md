---
item: 7.373.00
test: voc-datalake/lib/stacks/ingestion-stack.test.ts::VocIngestionStack scheduled tick fan-out grants > names each plugin's schedule rule as the migration's dry run counts its deployment skip
digest: 7d24188a36d7ba0c7666ebd8d2680d3a513255476b93061d494a6a7ea0fcdcca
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

The migration's freeze row and the first scheduled job that skips the deployment's branch while it is set (3h-M3s-1, "The scheduled jobs" in quiescence): each plugin's ingestion tick.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/ingestion-stack.test.ts -t '^VocIngestionStack scheduled tick fan-out grants > names each plugin'"'"'s schedule rule as the migration'"'"'s dry run counts its deployment skip$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

## Break

The ingestion stack names its tick rules otherwise than M1 reads them.

```diff
diff --git a/voc-datalake/lib/stacks/ingestion-stack.ts b/voc-datalake/lib/stacks/ingestion-stack.ts
--- a/voc-datalake/lib/stacks/ingestion-stack.ts
+++ b/voc-datalake/lib/stacks/ingestion-stack.ts
@@ -486,7 +486,7 @@
     // NOTE the rule name is built HERE, by hand — it does not come from any
     // shared construct — so a change to uniqueName() alone would miss it.
     if (schedule && scheduleRuleName) {
-      new events.Rule(this, `Schedule${capitalize(plugin.id)}`, {
+      new events.Rule(this, `Sched${capitalize(plugin.id)}`, {
         ruleName: scheduleRuleName,
         schedule,
         targets: [new targets.LambdaFunction(fn, {
```

## Red

```
 ❯ lib/stacks/ingestion-stack.test.ts (32 tests | 1 failed | 31 skipped) 586ms
   ❯ VocIngestionStack scheduled tick fan-out grants (7)
     × names each plugin's schedule rule as the migration's dry run counts its deployment skip 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 31 skipped (32)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/ingestion-stack.test.ts > VocIngestionStack scheduled tick fan-out grants > names each plugin's schedule rule as the migration's dry run counts its deployment skip
AssertionError: expected [ 'SchedAppReviewsIos', …(1) ] to strictly equal [ 'ScheduleAppReviewsIos', …(1) ]
- Expected
+ Received
-   "ScheduleAppReviewsIos",
-   "ScheduleWebscraper",
+   "SchedAppReviewsIos",
+   "SchedWebscraper",
 ❯ lib/stacks/ingestion-stack.test.ts:359:61
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/ingestion-stack.test.ts > VocIngestionStack scheduled tick fan-out grants > names each plugin's schedule rule as the migration's dry run counts its deployment skip 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 31 skipped (32)
```

```
 ✓ lib/stacks/ingestion-stack.test.ts > VocIngestionStack scheduled tick fan-out grants > names each plugin's schedule rule as the migration's dry run counts its deployment skip 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 31 skipped (32)
```

```
 ✓ lib/stacks/ingestion-stack.test.ts > VocIngestionStack scheduled tick fan-out grants > names each plugin's schedule rule as the migration's dry run counts its deployment skip 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 31 skipped (32)
```

## Reasons

- **Tests the item.** Names each plugin's schedule rule as the migration's dry run counts its deployment skip.
- **Real path.** The real CDK stacks synthesised (`lib/stacks/`), the template's IAM statements and rule ids read as deployed; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the ingestion stack names its tick rules otherwise than M1 reads them), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c): a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change moved the digest; the test and its Break unchanged; taken for voc-eval (voc-lead's 19:0x: train 37's moved entries are voc-eval3's). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4, voc-lead's carry log): not carried by m3-2-freeze; replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 at 0cee5f603 as 7.373.00, taken for voc-eval3/1 (voc-eval's 21:05 and the Mac's 21:06, which gave voc-eval2 the moved CDK vitest): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 739adfa8 at ab80989d4d0395ad4675c7ef541dc4a7164ec3b7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
