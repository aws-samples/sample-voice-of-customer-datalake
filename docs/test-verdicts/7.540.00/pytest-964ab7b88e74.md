---
item: 7.540.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py::test_a_hold_past_its_cap_alarms_even_when_its_recorded_end_is_ahead
digest: 7d3cbeaab0e72e5adf3addb47d80d5ae9537ae466876aba53c38034fc9f67fec
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: e95dcaafd
tree: 4034907de5b3e6d5f5af6726b802980e64e93a5b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the hold's follow-ups (the review of 7.533.00 and 7.534.00 at their carry), and one line for M3-2's route split.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py::test_a_hold_past_its_cap_alarms_even_when_its_recorded_end_is_ahead
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 41's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e95dcaafd.

## Break

the alarm's check reads the row's recorded hold end uncapped, so a hold past its four-hour cap but recorded far ahead never alarms

```diff
diff --git a/voc-datalake/lambda/jobs/retention/migration_hold.py b/voc-datalake/lambda/jobs/retention/migration_hold.py
--- a/voc-datalake/lambda/jobs/retention/migration_hold.py
+++ b/voc-datalake/lambda/jobs/retention/migration_hold.py
@@ -176,7 +176,7 @@
         raise
     if row is None or row.get('holder') != holder or row.get(migration_freeze.HOLD_UNTIL) != until:
         return {'status': 'nothing_to_do'}
-    end = migration_freeze.hold_end(row)   # the take's own reader (its cap)
+    end = migration_freeze.aware_time(row.get(migration_freeze.HOLD_UNTIL))  # voc-eval break
     if end is None or end > now:
         return {'status': 'nothing_to_do'}
     registries.emit(HOLD_PAST_MAX_METRIC, HOLD_PAST_MAX)
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py F   [100%]
voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py:136: in test_a_hold_past_its_cap_alarms_even_when_its_recorded_end_is_ahead
E   AssertionError: assert {'status': 'nothing_to_do'} == {'status': 'hold_past_max'}
E     
E     Differing items:
E     {'status': 'nothing_to_do'} != {'status': 'hold_past_max'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py::test_a_hold_past_its_cap_alarms_even_when_its_recorded_end_is_ahead
========================= 1 failed, 1 warning in 0.37s =========================
```

## Green

After `migration_hold.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py .   [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py .   [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py .   [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A hold past its cap alarms even when its recorded end is ahead.
- **Real path.** The real hold code (lambda/shared/migration_freeze.py, lambda/jobs/retention/migration_hold.py and scripts/workspaces/migrate_cutover.py) against moto's tables or its own store fakes, as the test says; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the alarm's check reads the row's recorded hold end uncapped, so a hold past its four-hour cap but recorded far ahead never alarms), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 41 as 7.540.00 (at e95dcaafd, tree 4034907d), the first record of this test. The Break, Red and Green above are this run's.
