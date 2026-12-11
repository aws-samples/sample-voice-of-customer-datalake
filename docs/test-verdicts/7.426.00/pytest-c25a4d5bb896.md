---
item: 7.426.00
test: voc-datalake/lambda/shared/test/test_migration_schedule_rules.py::test_the_trial_expiry_reaches_only_the_trial_workspaces_it_pauses
digest: bc0912de83accc42b23d92c85d079271608fdc60b61143fb504dc3be872feda6
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k
sha: 688a5a0a4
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

M3's schedule rule: M1's schedules check no longer refuses on the retention window and the trial expiry, the two schedules of the design's table that need no skip.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_schedule_rules.py::test_the_trial_expiry_reaches_only_the_trial_workspaces_it_pauses
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 24's frozen tip (the `tree` above), on Python 3.15.2. Recorded at 78db8383a, for voc-eval2, whose session was not running (voc-lead's ask).

## Break

The trial expiry's role reaches every partition (`*`), not a workspace's own rows only.

```diff
diff --git a/voc-datalake/lib/stacks/trial-expiry.ts b/voc-datalake/lib/stacks/trial-expiry.ts
--- a/voc-datalake/lib/stacks/trial-expiry.ts
+++ b/voc-datalake/lib/stacks/trial-expiry.ts
@@ -114,7 +114,7 @@
   grantKeyScopedWrites(workspacesTable, role, ['DeleteItem'], ['PLUGIN#*']);
   role.addToPolicy(new iam.PolicyStatement({
     sid: 'TrialActiveCheck', actions: ['dynamodb:ConditionCheckItem'], resources: [workspacesTable.tableArn],
-    conditions: leadingKeys(['WS#*']),
+    conditions: leadingKeys(['*']),
   }));
   role.addToPolicy(new iam.PolicyStatement({
     sid: 'TrialFormsList', actions: ['dynamodb:Query'], resources: [aggregatesTable.tableArn],
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_schedule_rules.py F       [100%]
voc-datalake/lambda/shared/test/test_migration_schedule_rules.py:109: in test_the_trial_expiry_reaches_only_the_trial_workspaces_it_pauses
E   AssertionError: leadingKeys(['WS#*'])
E   assert "leadingKeys(['WS#*'])" in "/**\n * A trial workspace's end, `voc-trial-expiry` (7.71.00; VocProcessingStack, added by bin/voc-datalake.ts throug...ents.Schedule.rate(cdk.Duration.hours(1)), events.RuleTargetInput.fromObject(TRIAL_EXPIRY_INPUT));\n  return job;\n}\n"
FAILED voc-datalake/lambda/shared/test/test_migration_schedule_rules.py::test_the_trial_expiry_reaches_only_the_trial_workspaces_it_pauses
========================= 1 failed, 1 warning in 0.36s =========================
```

## Green

After `trial-expiry.ts` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_schedule_rules.py .       [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_schedule_rules.py .       [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_schedule_rules.py .       [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The trial expiry reaches only the trial workspaces it pauses.
- **Real path.** The real M1 schedules check (migration_quiet.py), the retention window's real handler against moto with the migration lock taken, default as M2 creates it against moto, and the shipped stacks' and handlers' own lines; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys and outcomes are the test's literals, rows read back from moto or the shipped files' own lines, not values the code under test computed.
- **Fails on the break.** With the break (the trial expiry's role reaches every partition (`*`), not a workspace's own rows only), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 24 as 7.426.00 (at 78db8383a, tree fec66c02), for voc-eval2, whose session was not running: the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.426.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.426.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.426.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.426.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
