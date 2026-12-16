---
item: 7.534.00
test: voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py::test_the_end_is_written_in_utc
digest: f6027f8caf5a3eb843cdd5b9807abf94c8f95fbb5e2f598152a9faecd9aa7f7d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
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

3h-M3, the cut-over: the alarm at the hold's end (the design's step 6; decided 2026-12-10). `run --hold` puts one one-time EventBridge Scheduler entry at the hold's end; voc-retention's check raises an alarm only if the hold still stands then. It costs nothing unless a hold outlives its end: then one invocation. The cut-over's `run --apply` and `resume --apply` stay refused.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py::test_the_end_is_written_in_utc
```

## Break

In `voc-datalake/scripts/workspaces/migrate_hold_alarm.py`, `end = datetime.fromisoformat(hold_until).astimezone(UTC)` became `end = datetime.fromisoformat(hold_until)  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_hold_alarm.py b/voc-datalake/scripts/workspaces/migrate_hold_alarm.py
--- a/voc-datalake/scripts/workspaces/migrate_hold_alarm.py
+++ b/voc-datalake/scripts/workspaces/migrate_hold_alarm.py
@@ -93,7 +93,7 @@
 def at_expression(hold_until: str) -> str:
     """``at(…)`` for the hold's end, in UTC, rounded up to the second (``hold_until`` is an ISO time with its offset
     and its microseconds): never due before the end the check compares against."""
-    end = datetime.fromisoformat(hold_until).astimezone(UTC)
+    end = datetime.fromisoformat(hold_until)  # voc-eval3 break
     if end.microsecond:
         end = end.replace(microsecond=0) + timedelta(seconds=1)
     return f'at({end:%Y-%m-%dT%H:%M:%S})'
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py F             [100%]
voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py:113: in test_the_end_is_written_in_utc
E   AssertionError: assert 'at(2026-12-07T23:30:00)' == 'at(2026-12-07T21:30:00)'
E     
E     - at(2026-12-07T21:30:00)
E     ?                ^
E     + at(2026-12-07T23:30:00)
E     ?                ^
FAILED voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py::test_the_end_is_written_in_utc
========================= 1 failed, 1 warning in 0.36s =========================
```

## Green

After `migrate_hold_alarm.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py .             [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py .             [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py .             [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_the_end_is_written_in_utc`: as its name says. Real path: the hold's alarm (scripts/workspaces/migrate_hold_alarm.py, migrate_cutover.py's wiring) over moto's EventBridge Scheduler, and voc-retention's check (jobs/retention/migration_hold.py check_hold) through its handler over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the freeze (no pre-judge).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval3: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
