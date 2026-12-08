---
item: 7.469.00
test: voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py::test_a_flipped_run_failing_before_its_setup_frees_the_migration_lock
digest: 8bffc5955068901f093d6d991900a6d5491f23ad08c8d756cbe1da16366f092f
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: e1b8b3850
tree: 1ea02c5eaddf8745e4307efd1daf02a7ab97a2d1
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

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py F  [100%]
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py:45: in test_a_flipped_run_failing_before_its_setup_frees_the_migration_lock
E   AssertionError: assert 'erasure-r1' is None
E    +  where 'erasure-r1' = <function holder at 0xef6d8d435380>(dynamodb.Table(name='test-aggregates'), datetime.datetime(2026, 12, 8, 12, 0, 0, 400564, tzinfo=datetime.timezone.utc))
E    +    where <function holder at 0xef6d8d435380> = migration_lock.holder
E    +    and   datetime.datetime(2026, 12, 8, 12, 0, 0, 400564, tzinfo=datetime.timezone.utc) = <built-in method now of type object at 0xb342af962cb8>(datetime.timezone.utc)
E    +      where <built-in method now of type object at 0xb342af962cb8> = datetime.now
FAILED voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py::test_a_flipped_run_failing_before_its_setup_frees_the_migration_lock
========================= 1 failed, 1 warning in 0.51s =========================
```

## Green

After `migration_hold.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py .  [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py .  [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py .  [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A flipped run failing before its setup frees the migration lock.
- **Real path.** The real retention worker's handler (lambda/jobs/retention/handler.py, runs.py, migration_hold.py, engineering_lineage.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (release skips a flipped run that still has its workspace_id (its setup failed before dropping it), so the migration lock stays held), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 29 as 7.469.00 (at e1b8b3850, tree 1ea02c5e), the first record of this test. The Break, Red and Green above are this run's.
