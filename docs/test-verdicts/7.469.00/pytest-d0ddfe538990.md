---
item: 7.469.00
test: voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py::test_past_the_mark_defaults_job_waiting_for_the_migration_lock_renews_its_own_lock
digest: 8e01f6cf60eda9337ab086188457c96f2e52be15d68e0087a56ba3c5d798e45a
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

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py F     [100%]
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py:49: in test_past_the_mark_defaults_job_waiting_for_the_migration_lock_renews_its_own_lock
E   AssertionError: assert '2026-01-01T00:00:00+00:00' > '2026-01-01T00:00:00+00:00'
E    +  where '2026-01-01T00:00:00+00:00' = <built-in method isoformat of datetime.datetime object at 0xe13a6c251200>()
E    +    where <built-in method isoformat of datetime.datetime object at 0xe13a6c251200> = datetime.datetime(2026, 1, 1, 0, 0, tzinfo=datetime.timezone.utc).isoformat
FAILED voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py::test_past_the_mark_defaults_job_waiting_for_the_migration_lock_renews_its_own_lock
========================= 1 failed, 1 warning in 0.59s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py .     [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py .     [100%]
========================= 1 passed, 1 warning in 0.57s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py .     [100%]
========================= 1 passed, 1 warning in 0.57s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Past the mark defaults job waiting for the migration lock renews its own lock.
- **Real path.** The real retention worker's handler (lambda/jobs/retention/handler.py, runs.py, migration_hold.py, engineering_lineage.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (while a flipped run waits for the migration lock, its own one-erasure lock is no longer renewed), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 29 as 7.469.00 (at e1b8b3850, tree 1ea02c5e), the first record of this test. The Break, Red and Green above are this run's.
