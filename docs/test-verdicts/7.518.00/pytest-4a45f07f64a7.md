---
item: 7.518.00
test: voc-datalake/lambda/shared/test/test_reviewed_run.py::TestTheDryRun::test_a_dry_run_whose_report_or_sha256_file_is_already_there_is_refused_never_written_over[report]
digest: 55bee679ec44a29bb2577b563c23d18a372c2c25b0dc45f334c3ea502b78398e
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_reviewed_run.py::TestTheDryRun::test_a_dry_run_whose_report_or_sha256_file_is_already_there_is_refused_never_written_over[report]'
```

## Break

In `voc-datalake/scripts/workspaces/reviewed_run.py`, `handle = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)` became `handle = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/reviewed_run.py b/voc-datalake/scripts/workspaces/reviewed_run.py
--- a/voc-datalake/scripts/workspaces/reviewed_run.py
+++ b/voc-datalake/scripts/workspaces/reviewed_run.py
@@ -66,7 +66,7 @@
 def _new_file(path: Path, data: bytes) -> None:
     """``data`` in a new file readable by its operator alone (0600), as M1's reports: a file or a link already there
     is refused (``FileExistsError``, an OSError), never written through or over."""
-    handle = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
+    handle = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
     with os.fdopen(handle, 'wb') as out:
         out.write(data)
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ TestTheDryRun.test_a_dry_run_whose_report_or_sha256_file_is_already_there_is_refused_never_written_over[report] _
voc-datalake/lambda/shared/test/test_reviewed_run.py:54: in test_a_dry_run_whose_report_or_sha256_file_is_already_there_is_refused_never_written_over
    with pytest.raises(FileExistsError):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE FileExistsError

FAILED voc-datalake/lambda/shared/test/test_reviewed_run.py::TestTheDryRun::test_a_dry_run_whose_report_or_sha256_file_is_already_there_is_refused_never_written_over[report]
========================= 3 failed, 21 passed in 0.40s =========================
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

voc-datalake/lambda/shared/test/test_reviewed_run.py .                   [100%]

============================== 1 passed in 0.31s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_reviewed_run.py .                   [100%]

============================== 1 passed in 0.31s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_reviewed_run.py .                   [100%]

============================== 1 passed in 0.31s ===============================
```

## Reasons

`test_a_dry_run_whose_report_or_sha256_file_is_already_there_is_refused_never_written_over`: as its name says. This case: `report`. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
