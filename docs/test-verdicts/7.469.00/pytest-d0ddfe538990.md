---
item: 7.469.00
test: voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py::test_past_the_mark_defaults_job_waiting_for_the_migration_lock_renews_its_own_lock
digest: 28a378a44ae578bd9d8a86e84cc9303980798c282e58badfcb46cf5d6a97757d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: 4876bdbff
tree: baa4f181afd385e9101c7b935c30beb9b0f2d54b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over, M3-4's reverse reach (the Mac's 08:51 decision (A), a precondition of the mark): past the mark, an erasure naming the migration's default also reaches the deployment's old keys.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py::test_past_the_mark_defaults_job_waiting_for_the_migration_lock_renews_its_own_lock
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 29's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e1b8b3850.

## Break

While a flipped run waits for the migration lock, its own one-erasure lock is no longer renewed.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -656,7 +656,7 @@
     _renew_export_locks(aggregates_table, run)
     # 7.469.00: a default's job run as the deployment's scope waits for the migration lock too; its own
     # one-erasure lock (default's, through job_scope) stays renewed while it waits
-    _workspace_lock_call(aggregates_table, run, refresh_workspace_lock, 'renew')
+    # voc-eval break: renewal dropped
     if waiting:
         note_waiting(aggregates_table, run, waiting=True)
     carried = {**carried_state(run), 'generation': run['generation'], **({LOCK_WAITS: waits} if waits else {})}
```

## Red

```
_ test_past_the_mark_defaults_job_waiting_for_the_migration_lock_renews_its_own_lock _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py:49: in test_past_the_mark_defaults_job_waiting_for_the_migration_lock_renews_its_own_lock
    assert lock['locked_at'] > LONG_AGO.isoformat()   # renewed while it waits, not left to go stale
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert '2026-01-01T00:00:00+00:00' > '2026-01-01T00:00:00+00:00'
E    +  where '2026-01-01T00:00:00+00:00' = <built-in method isoformat of datetime.datetime object at 0xfe3dbbfdc8a0>()
E    +    where <built-in method isoformat of datetime.datetime object at 0xfe3dbbfdc8a0> = datetime.datetime(2026, 1, 1, 0, 0, tzinfo=datetime.timezone.utc).isoformat
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py::test_past_the_mark_defaults_job_waiting_for_the_migration_lock_renews_its_own_lock
============================== 1 failed in 0.48s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py::test_past_the_mark_defaults_job_waiting_for_the_migration_lock_renews_its_own_lock
============================== 1 passed in 0.45s ===============================
```

```
============================== 1 passed in 0.56s ===============================
```

```
============================== 1 passed in 0.47s ===============================
```

## Reasons

- **Tests the item.** Past the mark defaults job waiting for the migration lock renews its own lock.
- **Real path.** The real retention worker's handler (lambda/jobs/retention/handler.py, runs.py, migration_hold.py, engineering_lineage.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (while a flipped run waits for the migration lock, its own one-erasure lock is no longer renewed), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 29 as 7.469.00 (at e1b8b3850, tree 1ea02c5e), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.
