---
item: 7.373.00
test: voc-datalake/lib/stacks/ingestion-stack.test.ts::VocIngestionStack scheduled tick fan-out grants > names each plugin's schedule rule as the migration's dry run counts its deployment skip
digest: b9cf92c28469a439ea879c72fcc7a720759c9b658ec5484467d0a83f363a50ad
verdict: ACCEPT
evaluator: voc-eval/240
author: voc-mp-d/author
sha: 1454d1a9e
tree: a272131cb28734abf6d7b950c1aa7d208d682370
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

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose `voc-datalake` was made equal to train 11's frozen tip (the `tree` above), recorded at 1454d1a9e.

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
     × names each plugin's schedule rule as the migration's dry run counts its deployment skip 11ms
 Test Files  1 failed (1)
      Tests  1 failed | 31 skipped (32)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/ingestion-stack.test.ts > VocIngestionStack scheduled tick fan-out grants > names each plugin's schedule rule as the migration's dry run counts its deployment skip
AssertionError: expected [ 'SchedAppReviewsIos', …(1) ] to strictly equal [ 'ScheduleAppReviewsIos', …(1) ]
- Expected
+ Received
-   "ScheduleAppReviewsIos",
-   "ScheduleWebscraper",
+   "SchedAppReviewsIos",
+   "SchedWebscraper",
 ❯ lib/stacks/ingestion-stack.test.ts:363:61
```

The failure is the test's own expectation, shown above.

## Green

After `ingestion-stack.ts` was copied back and compared byte-identical to the staged file:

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
