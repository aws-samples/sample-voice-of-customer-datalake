---
item: 7.534.00
test: voc-datalake/lambda/shared/test/test_migrate_opening_hold.py::test_a_hold_whose_alarm_is_not_put_stops_before_it_is_recorded
digest: 8cbccf8403eed9a58d0ca9f680d616e3c6abac0fc5da8116f44a7626a0cd0814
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_opening_hold.py::test_a_hold_whose_alarm_is_not_put_stops_before_it_is_recorded
```

## Break

(Refitted to the code as it is now, the same rule: a hold whose alarm is not put no longer stops before it is recorded: the alarm's answer is read only after the hold is recorded, so a hold stands without its alarm before the stop hold_alarm_not_set.) In `voc-datalake/scripts/workspaces/migrate_opening.py`, `if not steps.store.schedule_hold(freeze_holder, hold_until):` became `if not steps.store.schedule_hold(freeze_holder, hold_until) and False:  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_opening.py b/voc-datalake/scripts/workspaces/migrate_opening.py
--- a/voc-datalake/scripts/workspaces/migrate_opening.py
+++ b/voc-datalake/scripts/workspaces/migrate_opening.py
@@ -294,10 +294,11 @@
     hold_until = cutover.hold_until_for(held_at.isoformat(), hold_max_seconds)
     # 7.534.00: the alarm at the hold's end first, so no hold stands without it (a schedule left by a record that
     # failed fires, finds no such hold and prints nothing)
-    if not steps.store.schedule_hold(freeze_holder, hold_until):
-        return _stop(HOLD_ALARM_NOT_SET, STEP_HOLD)
+    scheduled = steps.store.schedule_hold(freeze_holder, hold_until)  # voc-eval3 break
     if not steps.store.record_hold(freeze_holder, hold_until, held_at.isoformat()):
         return _stop(HOLD_NOT_RECORDED, STEP_HOLD)
+    if not scheduled:  # voc-eval3 break
+        return _stop(HOLD_ALARM_NOT_SET, STEP_HOLD)
     # 7.603.00 (j): the hold's own alarm covers the freeze from here; a check left fires, finds the hold, prints nothing
     left = {} if steps.store.delete_freeze_check(freeze_holder) else {'freeze_check_left': True}
     return {'status': cutover.m1.READY, 'outcome': HELD, 'freeze_lifted': False, cutover.HOLD_UNTIL: hold_until,
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_opening_hold.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_opening_hold.py:204: in test_a_hold_whose_alarm_is_not_put_stops_before_it_is_recorded
E   AssertionError: assert [('migration-...30:00+00:00')] == []
E     
E     Left contains one more item: ('migration-m3-run555', '2026-12-07T20:30:00+00:00', '2026-12-07T19:30:00+00:00')
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_opening_hold.py::test_a_hold_whose_alarm_is_not_put_stops_before_it_is_recorded
========================= 1 failed, 1 warning in 0.75s =========================
```

## Green

After `migrate_opening.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_opening_hold.py .           [100%]
========================= 1 passed, 1 warning in 0.71s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_opening_hold.py .           [100%]
========================= 1 passed, 1 warning in 0.71s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_opening_hold.py .           [100%]
========================= 1 passed, 1 warning in 0.71s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

7.534.00: no hold stands without its alarm at its end. Real path: the hold's alarm (scripts/workspaces/migrate_hold_alarm.py, migrate_cutover.py's wiring) over moto's EventBridge Scheduler, and voc-retention's check (jobs/retention/migration_hold.py check_hold) through its handler over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the freeze (no pre-judge).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval3: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change, with only the context that places it once in today's file (the lines around it moved); the Red and Green above are this run's.
