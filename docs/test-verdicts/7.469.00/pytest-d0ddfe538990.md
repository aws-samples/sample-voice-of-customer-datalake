---
item: 7.469.00
test: voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py::test_past_the_mark_defaults_job_waiting_for_the_migration_lock_renews_its_own_lock
digest: 4a93ef2d1c1b173008f6186eeb58f48a2446420e8d51ef41c8147561fecd5788
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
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
@@ -540,7 +540,7 @@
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

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_past_the_mark_defaults_job_waiting_for_the_migration_lock_renews_its_own_lock _
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py:49: in test_past_the_mark_defaults_job_waiting_for_the_migration_lock_renews_its_own_lock
    assert lock['locked_at'] > LONG_AGO.isoformat()   # renewed while it waits, not left to go stale
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert '2026-01-01T00:00:00+00:00' > '2026-01-01T00:00:00+00:00'
E    +  where '2026-01-01T00:00:00+00:00' = <built-in method isoformat of datetime.datetime object at 0xed2cd30ecd20>()
E    +    where <built-in method isoformat of datetime.datetime object at 0xed2cd30ecd20> = datetime.datetime(2026, 1, 1, 0, 0, tzinfo=datetime.timezone.utc).isoformat
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,279+0000","service":"test-voc","workspace_id":"ws_01M9JFJXRANYWS65M399PMH90G"}
{"level":"INFO","location":"take:128","message":"The migration lock is held by another holder","timestamp":"2026-12-11 12:00:00,467+0000","service":"test-voc","mode":"erase","tries":26,"workspace_id":"ws_01M9JFJXRANYWS65M399PMH90G"}
------------------------------ Captured log call -------------------------------
INFO     test-voc:platform_workspaces.py:195 Default created for the migration
INFO     test-voc:migration_hold.py:128 The migration lock is held by another holder
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py::test_past_the_mark_defaults_job_waiting_for_the_migration_lock_renews_its_own_lock
============================== 1 failed in 0.57s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py .     [100%]

============================== 1 passed in 0.54s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py .     [100%]

============================== 1 passed in 0.54s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py .     [100%]

============================== 1 passed in 0.54s ===============================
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
