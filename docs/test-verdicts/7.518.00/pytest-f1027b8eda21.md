---
item: 7.518.00
test: voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheDryRun::test_a_finished_delete_of_default_is_not_running
digest: 365454070c0d85f49857fd00846c972a8f8038c14c2261da3a36317c61ad0a2e
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
sha: 16f6402a9e84b40c4a311845fcc7de734bc03089
tree: dad8343324350f6ad87a1f957a6a2baf4dd2b221
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M4, the discard, slice 1 (docs/multi-workspace.md, "Rollback, the 30 days, the cleanup and the discard"): an operator abandons the migration's copy before any cut-over, reviewed.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheDryRun::test_a_finished_delete_of_default_is_not_running
```

## Break

In `voc-datalake/scripts/workspaces/migrate_discard.py`, `_UNFINISHED: Final = (workspace_deletes.WAITING, workspace_deletes.RUNNING, workspace_deletes.FAILED)` became `_UNFINISHED: Final = (workspace_deletes.WAITING, workspace_deletes.RUNNING, workspace_deletes.FAILED, 'cancelled')  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_discard.py b/voc-datalake/scripts/workspaces/migrate_discard.py
--- a/voc-datalake/scripts/workspaces/migrate_discard.py
+++ b/voc-datalake/scripts/workspaces/migrate_discard.py
@@ -113,7 +113,7 @@
 #: Committed but its job not started (the invoke failed): resume it (POST /platform/workspaces/{d}/delete/resume).
 DISCARD_NOT_STARTED: Final = 'discard_requested_not_started'
 #: A delete job's statuses that are not finished (shared/workspace_deletes.py).
-_UNFINISHED: Final = (workspace_deletes.WAITING, workspace_deletes.RUNNING, workspace_deletes.FAILED)
+_UNFINISHED: Final = (workspace_deletes.WAITING, workspace_deletes.RUNNING, workspace_deletes.FAILED, 'cancelled')  # voc-eval3 break
 #: The report's fields an applied run's record keeps: what the run did and who reviewed it, never a report's content.
 RUN_FIELDS: Final = ('step', 'status', 'outcome', 'reason', 'error_code', 'workspace_id', 'operator', 'reviewer',
                      'legal_basis', 'report_sha256', 'job_status')
```

## Red

The test file run on this break; its section, red at its own assertion:

```
________ TestTheDryRun.test_a_finished_delete_of_default_is_not_running ________
voc-datalake/lambda/shared/test/test_migrate_discard_script.py:182: in test_a_finished_delete_of_default_is_not_running
    assert _dry_run(script, fake)['status'] == 'ready'
E   AssertionError: assert 'refused' == 'ready'
E     
E     - ready
E     + refused

FAILED voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheDryRun::test_a_finished_delete_of_default_is_not_running
========================= 1 failed, 44 passed in 0.93s =========================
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

voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]

============================== 1 passed in 0.67s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]

============================== 1 passed in 0.53s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]

============================== 1 passed in 1.51s ===============================
```

## Reasons

`test_a_finished_delete_of_default_is_not_running`: as its name says. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
