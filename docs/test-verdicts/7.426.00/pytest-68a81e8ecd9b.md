---
item: 7.426.00
test: voc-datalake/lambda/shared/test/test_migration_schedule_rules.py::test_the_retention_window_takes_the_migration_lock_before_it_runs_and_a_daily_one_held_out_runs_nothing
digest: a8a8403e4df9247ede773613f90883e3f319858e0ada94efc4ad31dc7a5c8440
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-k
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1679,1 +1679,1 @@
-            state['skipped'] = migration_hold.SKIPPED_FOR
+            state['skipped'] = None  # voc-eval break
```

## Red

```
_ test_the_retention_window_takes_the_migration_lock_before_it_runs_and_a_daily_one_held_out_runs_nothing _
<scratch>/voc-datalake/lambda/shared/test/test_migration_schedule_rules.py:88: in test_the_retention_window_takes_the_migration_lock_before_it_runs_and_a_daily_one_held_out_runs_nothing
    assert "state['skipped'] = migration_hold.SKIPPED_FOR" in handler
E   assert "state['skipped'] = migration_hold.SKIPPED_FOR" in '"""voc-retention: the opt-in per-source retention and erasure worker.\n\nThe only Lambda that deletes customer feedba...nstrumented_handler\ndef lambda_handler(event: dict, context: Any) -> dict:\n    return handle_event(event, context)\n'
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_schedule_rules.py::test_the_retention_window_takes_the_migration_lock_before_it_runs_and_a_daily_one_held_out_runs_nothing
============================== 1 failed in 1.24s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_schedule_rules.py::test_the_retention_window_takes_the_migration_lock_before_it_runs_and_a_daily_one_held_out_runs_nothing
============================== 1 passed in 1.22s ===============================
```

```
============================== 1 passed in 1.21s ===============================
```

```
============================== 1 passed in 1.22s ===============================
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
- **Refitted** by voc-eval2/1 at e25cf6149: the Break above is the earlier one's rule on the code as 7.616.00 left it (the same line, its context moved); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
