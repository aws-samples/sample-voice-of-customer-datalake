---
item: 7.533.00
test: voc-datalake/lambda/shared/test/test_migrate_hold_report.py::test_a_held_run_reports_its_hold_and_its_end_and_keeps_the_freeze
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_hold_report.py::test_a_held_run_reports_its_hold_and_its_end_and_keeps_the_freeze
```

## Break

In `voc-datalake/scripts/workspaces/migrate_cutover.py`, `'held': True if answer.get('outcome') == 'held' else None}` became `'held': None}  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -678,7 +678,7 @@
             # 7.525.00: why an injected step (the counters, the last check) stopped, its own reason or AWS code
             'step_reason': _code(answer.get('step_reason') or answer.get('last_check_reason')),
             # 7.533.00: a held opening (``run --hold``: it ended after the routes, for ``resume``)
-            'held': True if answer.get('outcome') == 'held' else None}
+            'held': None}  # voc-eval3 break
     return {name: value for name, value in kept.items() if value is not None}
 
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
______ test_a_held_run_reports_its_hold_and_its_end_and_keeps_the_freeze _______
voc-datalake/lambda/shared/test/test_migrate_hold_report.py:59: in test_a_held_run_reports_its_hold_and_its_end_and_keeps_the_freeze
    assert (report.get('opening_held'), report.get('hold_until')) == (True, UNTIL)
E   AssertionError: assert (None, None) == (True, '2026-...:30:00+00:00')
E     
E     At index 0 diff: None != True
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_hold_report.py::test_a_held_run_reports_its_hold_and_its_end_and_keeps_the_freeze
========================= 2 failed, 26 passed in 0.80s =========================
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

============================== 1 passed in 0.41s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_hold_report.py .            [100%]

============================== 1 passed in 0.42s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_hold_report.py .            [100%]

============================== 1 passed in 0.41s ===============================
```

## Reasons

Round 1's S-5 and S-6: through run_step, a held opening's end in the report beside ``opening_held``. Real path: M3's hold and resume (scripts/workspaces/migrate_cutover.py, migrate_opening.py), the freeze row's hold reader (shared/migration_freeze.py) and voc-retention's take (jobs/retention/migration_hold.py) over moto's tables, or over the test's recording stores where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-e's 401f94716, voc-lead.md 04:0x), its breaks run again here on the freeze.
