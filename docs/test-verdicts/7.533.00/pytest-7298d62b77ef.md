---
item: 7.533.00
test: voc-datalake/lambda/shared/test/test_migrate_hold_report.py::test_a_resume_whose_step_7_began_is_taken_past_the_holds_end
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_hold_report.py::test_a_resume_whose_step_7_began_is_taken_past_the_holds_end
```

## Break

In `voc-datalake/scripts/workspaces/migrate_cutover.py`, `if isinstance(frozen.get(OPENING_BEGUN_AT), str):` became `if False:  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -873,7 +873,7 @@
 def _hold_checks(frozen: Mapping[str, Any], shown: dict[str, Any], now: Callable[[], datetime]) -> dict[str, Any]:
     """``_resume_checks``' hold: a begun step 7 taken whatever the hold's end; else a readable end still ahead."""
     until = frozen.get(HOLD_UNTIL)
-    if isinstance(frozen.get(OPENING_BEGUN_AT), str):
+    if False:  # voc-eval3 break
         # step 7 began (round 1's S-2): forward-only, so it is resumed whatever the hold's end, never stranded
         return {**shown, HOLD_UNTIL: until, 'opening_begun': True}
     if not isinstance(until, str):
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_________ test_a_resume_whose_step_7_began_is_taken_past_the_holds_end _________
voc-datalake/lambda/shared/test/test_migrate_hold_report.py:78: in test_a_resume_whose_step_7_began_is_taken_past_the_holds_end
    assert (report['status'], report['outcome'], report['opening_begun']) == ('ready', 'resumed', True)
                              ^^^^^^^^^^^^^^^^^
E   KeyError: 'outcome'

FAILED voc-datalake/lambda/shared/test/test_migrate_hold_report.py::test_a_resume_whose_step_7_began_is_taken_past_the_holds_end
========================= 1 failed, 27 passed in 0.83s =========================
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

============================== 1 passed in 0.39s ===============================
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

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_hold_report.py .            [100%]

============================== 1 passed in 0.40s ===============================
```

## Reasons

Round 1's S-2: open_writes is forward-only, so a resume that stopped after it is never stranded. Real path: M3's hold and resume (scripts/workspaces/migrate_cutover.py, migrate_opening.py), the freeze row's hold reader (shared/migration_freeze.py) and voc-retention's take (jobs/retention/migration_hold.py) over moto's tables, or over the test's recording stores where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-e's 401f94716, voc-lead.md 04:0x), its breaks run again here on the freeze.
