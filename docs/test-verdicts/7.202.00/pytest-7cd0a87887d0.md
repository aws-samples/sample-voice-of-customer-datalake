---
item: 7.202.00
test: voc-datalake/lambda/shared/test/test_project_delete_record.py::test_the_finish_time_is_read_in_utc_or_not_at_all[another-zone-in-utc]
digest: bf653c34dca23d788a958f0b8c21ac5379c3c421587dd2cebcf4ee519f9473cc
verdict: ACCEPT
evaluator: voc-eval/105
author: voc-mp-d/author
sha: b77f0f3fa
tree: b92f7446ab756d98fc3594dc8d40c9a92cda6a9f
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The audit backfill's shared core (shared/project_delete_record.py): a finished project delete's missing `AUDIT#delete` row is found by its key, else an older timestamped row in a window around the META's `deleted_at` (read in UTC), and is written once with the delete's own time (`unknown` without a usable one) and `recorded_at` the writing; the API's late row and the operator's backfill share it.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_project_delete_record.py::test_the_finish_time_is_read_in_utc_or_not_at_all[another-zone-in-utc]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at b77f0f3fa, the carry's base.

## Break

The finish time is kept in its own zone, not read in UTC.

```diff
diff --git a/voc-datalake/lambda/shared/project_delete_record.py b/voc-datalake/lambda/shared/project_delete_record.py
--- a/voc-datalake/lambda/shared/project_delete_record.py
+++ b/voc-datalake/lambda/shared/project_delete_record.py
@@ -39,7 +39,7 @@
     if at is None:
         return None
     try:
-        at = at.astimezone(UTC)
+        at = at
     except OverflowError:
         return None
     # A time at either end of the calendar has no window around it.
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_delete_record.py F          [100%]
voc-datalake/lambda/shared/test/test_project_delete_record.py:73: in test_the_finish_time_is_read_in_utc_or_not_at_all
E   AssertionError: assert '2026-11-20T12:00:05+02:00' == '2026-11-20T10:00:05+00:00'
E     
E     - 2026-11-20T10:00:05+00:00
E     ?             ^        ^
E     + 2026-11-20T12:00:05+02:00
E     ?             ^        ^
FAILED voc-datalake/lambda/shared/test/test_project_delete_record.py::test_the_finish_time_is_read_in_utc_or_not_at_all[another-zone-in-utc]
========================= 1 failed, 1 warning in 0.41s =========================
```

## Green

After `project_delete_record.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_delete_record.py .          [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_delete_record.py .          [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_delete_record.py .          [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A finish time in another zone is read in UTC (the keys' zone).
- **Real path.** The real `shared.project_delete_record` functions over the suite's moto projects table, the store edge.
- **Not a tautology.** The expected times, keys and answers are literals of the test, not values the code under test computed.
- **Fails on the break.** With the zone kept, the time differs from its UTC form (line 73).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/105 on voc-lead's carry of 7.189.00 as 7.202.00 (tree b92f7446, at b77f0f3fa), the first record of this test: the Break, Red and Green above are this run's.
