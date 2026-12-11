---
item: 7.533.00
test: voc-datalake/lambda/shared/test/test_migrate_hold.py::test_the_retention_hold_reader_is_lockstep_with_the_runs_holder_and_cap
digest: c2975df2d92e06b4cef20c13dbaeadc907eb66ef1dd1c2c1b884bb7f90f70eff
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: 6e618332404fe6075bbf1cbcaf2d8f9117084e8f
tree: 789524e2c5e9696aa921bf2064c0fa79ab2568e9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over, slice M3-5: the hold, the design's step 6 (an operator's script; `run --apply` and `resume --apply` stay refused from the command line until M3-3b's verify and its read-back and M2's counters' rebuild land). The hold is a stopped run: `run --hold` ends after step 5's routes with the freeze and the mark standing, and `resume` takes step 7 in a new run, within `--hold-max`, or M4's rollback takes the way back. A stopped run frees the migration lock, so the erasure and the retention window now read the hold and wait while it stands (TENETS.md D5's row).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_hold.py::test_the_retention_hold_reader_is_lockstep_with_the_runs_holder_and_cap
```

## Break

In `voc-datalake/scripts/workspaces/migrate_cutover.py`, `HOLD_MAX_CAP_SECONDS: Final = migration_freeze.HOLD_CAP_SECONDS` became `HOLD_MAX_CAP_SECONDS: Final = migration_freeze.HOLD_CAP_SECONDS - 1  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -184,7 +184,7 @@
 #: a ``--hold-max`` over the cap) and its outcomes.
 RESUME: Final = 'resume'
 HOLD_MAX_DEFAULT_SECONDS: Final = 3600
-HOLD_MAX_CAP_SECONDS: Final = migration_freeze.HOLD_CAP_SECONDS
+HOLD_MAX_CAP_SECONDS: Final = migration_freeze.HOLD_CAP_SECONDS - 1  # voc-eval3 break
 HOLD_UNTIL: Final = migration_freeze.HOLD_UNTIL
 NOT_MARKED: Final = 'not_marked'
 MARK_NOT_DEFAULT: Final = 'mark_not_default'
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
___ test_the_retention_hold_reader_is_lockstep_with_the_runs_holder_and_cap ____
voc-datalake/lambda/shared/test/test_migrate_hold.py:194: in test_the_retention_hold_reader_is_lockstep_with_the_runs_holder_and_cap
    assert migration_freeze.HOLD_CAP_SECONDS == script.HOLD_MAX_CAP_SECONDS
E   AssertionError: assert 14400 == 14399
E    +  where 14400 = migration_freeze.HOLD_CAP_SECONDS
E    +  and   14399 = <module 'migrate_cutover' from '<scratch>/voc-datalake/scripts/workspaces/migrate_cutover.py'>.HOLD_MAX_CAP_SECONDS
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_hold.py::test_the_retention_hold_reader_is_lockstep_with_the_runs_holder_and_cap
============================== 1 failed in 0.42s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_hold.py .                   [100%]

============================== 1 passed in 0.39s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_hold.py .                   [100%]

============================== 1 passed in 0.38s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_hold.py .                   [100%]

============================== 1 passed in 0.38s ===============================
```

## Reasons

shared/migration_freeze.py reads M3's hold by the run's own holder prefix and cap (7.533.00, B1). Real path: M3's hold and resume (scripts/workspaces/migrate_cutover.py, migrate_opening.py), the freeze row's hold reader (shared/migration_freeze.py) and voc-retention's take (jobs/retention/migration_hold.py) over moto's tables, or over the test's recording stores where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-e's 401f94716, voc-lead.md 04:0x), its breaks run again here on the freeze.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
