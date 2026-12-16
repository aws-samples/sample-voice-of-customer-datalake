---
item: 7.426.00
test: voc-datalake/lambda/shared/test/test_migration_schedule_rules.py::test_the_retention_window_takes_the_migration_lock_before_it_runs_and_a_daily_one_held_out_runs_nothing
digest: 5fb2f9fa575a9cbc128f1a1df5a67fbdd89c13c4868fb283016f318c13195777
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-k
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_schedule_rules.py::test_the_retention_window_takes_the_migration_lock_before_it_runs_and_a_daily_one_held_out_runs_nothing
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 24's frozen tip (the `tree` above), on Python 3.15.2. Recorded at 78db8383a, for voc-eval2, whose session was not running (voc-lead's ask).

## Break

A daily window held out by the migration lock completes without saying it was skipped for it.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1604,7 +1604,7 @@
             # A daily window that cannot take it at its start is skipped at once, never queued nor slept on: the next
             # day's run covers the same windows, and a chain of waiting windows would bill its sleep and repeat their
             # deletes.
-            state['skipped'] = migration_hold.SKIPPED_FOR
+            state['skipped'] = None  # voc-eval break
             return _finish(aggregates_table, state, STATUS_COMPLETED)
         if held == migration_hold.LOCKED_OUT:
             return _hand_over_unchanged(aggregates_table, context, event, state, waiting=True)
```

## Red

```
_ test_the_retention_window_takes_the_migration_lock_before_it_runs_and_a_daily_one_held_out_runs_nothing _
<scratch>/voc-datalake/lambda/shared/test/test_migration_schedule_rules.py:88: in test_the_retention_window_takes_the_migration_lock_before_it_runs_and_a_daily_one_held_out_runs_nothing
    assert "state['skipped'] = migration_hold.SKIPPED_FOR" in handler
E   assert "state['skipped'] = migration_hold.SKIPPED_FOR" in '"""voc-retention: the opt-in per-source retention and erasure worker.\n\nThe only Lambda that deletes customer feedba...nstrumented_handler\ndef lambda_handler(event: dict, context: Any) -> dict:\n    return handle_event(event, context)\n'
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_schedule_rules.py::test_the_retention_window_takes_the_migration_lock_before_it_runs_and_a_daily_one_held_out_runs_nothing
============================== 1 failed in 0.41s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_schedule_rules.py::test_the_retention_window_takes_the_migration_lock_before_it_runs_and_a_daily_one_held_out_runs_nothing
============================== 1 passed in 0.39s ===============================
```

```
============================== 1 passed in 0.80s ===============================
```

```
============================== 1 passed in 0.60s ===============================
```

## Reasons

- **Tests the item.** The retention window takes the migration lock before it runs and a daily one held out runs nothing.
- **Real path.** The real M1 schedules check (migration_quiet.py), the retention window's real handler against moto with the migration lock taken, default as M2 creates it against moto, and the shipped stacks' and handlers' own lines; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys and outcomes are the test's literals, rows read back from moto or the shipped files' own lines, not values the code under test computed.
- **Fails on the break.** With the break (a daily window held out by the migration lock completes without saying it was skipped for it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 24 as 7.426.00 (at 78db8383a, tree fec66c02), for voc-eval2, whose session was not running: the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.426.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.426.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.426.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.426.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
