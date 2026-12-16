---
item: 7.469.00
test: voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py::test_a_flipped_run_failing_before_its_setup_frees_the_migration_lock
digest: b71730a43c33070b931cdf54ec8a35a8111eb7db0aefe5e4bef3d05d08304dc3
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py::test_a_flipped_run_failing_before_its_setup_frees_the_migration_lock
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 29's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e1b8b3850.

## Break

release skips a flipped run that still has its workspace_id (its setup failed before dropping it), so the migration lock stays held.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/migration_hold.py b/voc-datalake/lambda/jobs/retention/migration_hold.py
--- a/voc-datalake/lambda/jobs/retention/migration_hold.py
+++ b/voc-datalake/lambda/jobs/retention/migration_hold.py
@@ -158,4 +158,6 @@
 
 def release(table: Any, run: dict[str, Any]) -> None:
     """At the finish, completed or failed: free the run's hold (a no-op when another holder has it)."""
+    if run.get('as_deployment_of') and run.get('workspace_id'):  # voc-eval break
+        return  # voc-eval break
     _quietly(migration_lock.release, table, run, 'release')
```

## Red

```
_____ test_a_flipped_run_failing_before_its_setup_frees_the_migration_lock _____
<scratch>/voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py:45: in test_a_flipped_run_failing_before_its_setup_frees_the_migration_lock
    assert migration_lock.holder(aws['aggregates'], datetime.now(UTC)) is None   # released as the deployment's run
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert 'erasure-r1' is None
E    +  where 'erasure-r1' = <function holder at 0xec066b9ab690>(dynamodb.Table(name='test-aggregates'), datetime.datetime(2026, 12, 16, 12, 0, 0, 292383, tzinfo=datetime.timezone.utc))
E    +    where <function holder at 0xec066b9ab690> = migration_lock.holder
E    +    and   datetime.datetime(2026, 12, 16, 12, 0, 0, 292383, tzinfo=datetime.timezone.utc) = <built-in method now of type object at 0xc28dfae22cb8>(datetime.timezone.utc)
E    +      where <built-in method now of type object at 0xc28dfae22cb8> = datetime.now
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py::test_a_flipped_run_failing_before_its_setup_frees_the_migration_lock
============================== 1 failed in 0.38s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py::test_a_flipped_run_failing_before_its_setup_frees_the_migration_lock
============================== 1 passed in 0.35s ===============================
```

```
============================== 1 passed in 0.36s ===============================
```

```
============================== 1 passed in 0.36s ===============================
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
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.
