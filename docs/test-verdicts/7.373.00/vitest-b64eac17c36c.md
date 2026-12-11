---
item: 7.373.00
test: voc-datalake/lib/stacks/ingestion-stack.test.ts::VocIngestionStack scheduled tick fan-out grants > names each plugin's schedule rule as the migration's dry run counts its deployment skip
digest: 99997a62effac472ad3eaebac6cc157cb9e5cf2735a5dd4a281fe318e754c795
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

The recorded break replayed on this tree:

```
 × lib/stacks/ingestion-stack.test.ts > VocIngestionStack scheduled tick fan-out grants > names each plugin's schedule rule as the migration's dry run counts its deployment skip 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 31 skipped (32)
 FAIL  lib/stacks/ingestion-stack.test.ts > VocIngestionStack scheduled tick fan-out grants > names each plugin's schedule rule as the migration's dry run counts its deployment skip
AssertionError: expected [ 'SchedAppReviewsIos', …(1) ] to strictly equal [ 'ScheduleAppReviewsIos', …(1) ]
- Expected
+ Received
```

## Green

Three runs after restoring (byte-equal), one at a time.

```
 ✓ lib/stacks/ingestion-stack.test.ts > VocIngestionStack scheduled tick fan-out grants > names each plugin's schedule rule as the migration's dry run counts its deployment skip 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 31 skipped (32)
```

```
 ✓ lib/stacks/ingestion-stack.test.ts > VocIngestionStack scheduled tick fan-out grants > names each plugin's schedule rule as the migration's dry run counts its deployment skip 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 31 skipped (32)
```

```
 ✓ lib/stacks/ingestion-stack.test.ts > VocIngestionStack scheduled tick fan-out grants > names each plugin's schedule rule as the migration's dry run counts its deployment skip 2ms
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
