---
item: 7.469.00
test: voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py::test_a_flipped_run_failing_before_its_setup_frees_the_migration_lock
digest: 6962aa8c802647d28f77b201b852c6e40715a4b9c6d0cc1d0c67cc0d4f237626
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py::test_a_flipped_run_failing_before_its_setup_frees_the_migration_lock
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 29's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e1b8b3850.

## Break

release skips a flipped run that still has its workspace_id (its setup failed before dropping it), so the migration lock stays held.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/migration_hold.py b/voc-datalake/lambda/jobs/retention/migration_hold.py
--- a/voc-datalake/lambda/jobs/retention/migration_hold.py
+++ b/voc-datalake/lambda/jobs/retention/migration_hold.py
@@ -117,4 +117,6 @@
 
 def release(table: Any, run: dict[str, Any]) -> None:
     """At the finish, completed or failed: free the run's hold (a no-op when another holder has it)."""
+    if run.get('as_deployment_of') and run.get('workspace_id'):  # voc-eval break
+        return  # voc-eval break
     _quietly(migration_lock.release, table, run, 'release')
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_____ test_a_flipped_run_failing_before_its_setup_frees_the_migration_lock _____
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py:45: in test_a_flipped_run_failing_before_its_setup_frees_the_migration_lock
    assert migration_lock.holder(aws['aggregates'], datetime.now(UTC)) is None   # released as the deployment's run
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert 'erasure-r1' is None
E    +  where 'erasure-r1' = <function holder at 0xfae8313dcb40>(dynamodb.Table(name='test-aggregates'), datetime.datetime(2026, 12, 11, 12, 0, 0, 368006, tzinfo=datetime.timezone.utc))
E    +    where <function holder at 0xfae8313dcb40> = migration_lock.holder
E    +    and   datetime.datetime(2026, 12, 11, 12, 0, 0, 368006, tzinfo=datetime.timezone.utc) = <built-in method now of type object at 0xc53692292cb8>(datetime.timezone.utc)
E    +      where <built-in method now of type object at 0xc53692292cb8> = datetime.now
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,277+0000","service":"test-voc","workspace_id":"ws_01M9JFJXRA0X31J3GMTRVC9D65"}
{"level":"ERROR","location":"_run:1560","message":"Retention run failed","timestamp":"2026-12-11 12:00:00,360+0000","service":"test-voc","mode":"erase","error_type":"ValueError","workspace_id":"ws_01M9JFJXRA0X31J3GMTRVC9D65"}
{"_aws": {"Timestamp": 1796990400360, "CloudWatchMetrics": [{"Namespace": "VoC", "Dimensions": [["service"], ["service", "error_type"]], "Metrics": [{"Name": "RetentionRunFailed", "Unit": "Count"}]}]}, "service": "test-voc", "error_type": "ValueError", "RetentionRunFailed": 1}
------------------------------ Captured log call -------------------------------
INFO     test-voc:platform_workspaces.py:195 Default created for the migration
ERROR    test-voc:handler.py:1560 Retention run failed
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py::test_a_flipped_run_failing_before_its_setup_frees_the_migration_lock
============================== 1 failed in 0.46s ===============================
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

voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py .  [100%]

============================== 1 passed in 0.41s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py .  [100%]

============================== 1 passed in 0.42s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py .  [100%]

============================== 1 passed in 0.41s ===============================
```

## Reasons

- **Tests the item.** A flipped run failing before its setup frees the migration lock.
- **Real path.** The real retention worker's handler (lambda/jobs/retention/handler.py, runs.py, migration_hold.py, engineering_lineage.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (release skips a flipped run that still has its workspace_id (its setup failed before dropping it), so the migration lock stays held), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 29 as 7.469.00 (at e1b8b3850, tree 1ea02c5e), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
