---
item: 7.533.00
test: voc-datalake/lambda/shared/test/test_migrate_hold_report.py::test_the_wired_store_marks_step_7_and_the_hold_on_m3s_freeze_row_only_for_its_holder
digest: bbb28cadcb61b4d28b4c3e9a902dcc7ccf5f1a91adf73b37e9267a620ba1f1da
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: b00a9ee685589fdf05ad165fd31be13e3a74c596
tree: 529f652d9b572359259105d12d7c2a484ba15ca2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_hold_report.py::test_the_wired_store_marks_step_7_and_the_hold_on_m3s_freeze_row_only_for_its_holder
```

## Break

In `voc-datalake/scripts/workspaces/migrate_cutover.py`, `ConditionExpression='#holder = :holder', ExpressionAttributeNames={**names, '#holder': 'holder'},` became `ConditionExpression='attribute_exists(pk) OR #holder = :holder', ExpressionAttributeNames={**names, '#holder': 'holder'},`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -927,7 +927,7 @@
     names = {f'#a{n}': name for n, name in enumerate(values)}
     return update_unless_condition_fails(
         workspaces, Key=dict(FREEZE_KEY), UpdateExpression='SET ' + ', '.join(f'{key} = :v{key[2:]}' for key in names),
-        ConditionExpression='#holder = :holder', ExpressionAttributeNames={**names, '#holder': 'holder'},
+        ConditionExpression='attribute_exists(pk) OR #holder = :holder', ExpressionAttributeNames={**names, '#holder': 'holder'},
         ExpressionAttributeValues={**{f':v{n}': value for n, value in enumerate(values.values())},
                                    ':holder': freeze_holder})
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_the_wired_store_marks_step_7_and_the_hold_on_m3s_freeze_row_only_for_its_holder _
voc-datalake/lambda/shared/test/test_migrate_hold_report.py:110: in test_the_wired_store_marks_step_7_and_the_hold_on_m3s_freeze_row_only_for_its_holder
    assert store.mark_opening_begun('migration-m3-other', at) is False   # another run's freeze
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert True is False
E    +  where True = <function store_for.<locals>.<lambda> at 0xffedc32e6da0>('migration-m3-other', '2026-12-07T22:00:00+00:00')
E    +    where <function store_for.<locals>.<lambda> at 0xffedc32e6da0> = Store(default_holder=<function store_for.<locals>.<lambda> at 0xffedc32e77f0>, meta=<function store_for.<locals>.<lamb...als>.schedule at 0xffedc34e73d0>, delete_hold_schedule=<function _hold_alarm_wiring.<locals>.delete at 0xffedc34e7320>).mark_opening_begun

FAILED voc-datalake/lambda/shared/test/test_migrate_hold_report.py::test_the_wired_store_marks_step_7_and_the_hold_on_m3s_freeze_row_only_for_its_holder
========================= 2 failed, 26 passed in 0.81s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_hold_report.py .            [100%]

============================== 1 passed in 0.55s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_hold_report.py .            [100%]

============================== 1 passed in 0.55s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_hold_report.py .            [100%]

============================== 1 passed in 0.55s ===============================
```

## Reasons

Through ``store_for``'s own wiring: step 7's start as ``opening_begun_at``, the hold as ``hold_until``, each written only while the row's holder is the one given. Real path: M3's hold and resume (scripts/workspaces/migrate_cutover.py, migrate_opening.py), the freeze row's hold reader (shared/migration_freeze.py) and voc-retention's take (jobs/retention/migration_hold.py) over moto's tables, or over the test's recording stores where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-e's 401f94716, voc-lead.md 04:0x), its breaks run again here on the freeze.
