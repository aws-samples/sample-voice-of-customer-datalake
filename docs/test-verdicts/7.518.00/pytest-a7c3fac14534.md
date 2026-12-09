---
item: 7.518.00
test: voc-datalake/lambda/shared/test/test_reviewed_run.py::TestTheApply::test_no_dry_run_is_refused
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_reviewed_run.py::TestTheApply::test_no_dry_run_is_refused
```

## Break

In `voc-datalake/scripts/workspaces/reviewed_run.py`, `raise ApplyRefused(f'no reviewed dry run at {report_path}: run the dry run first, then have it reviewed')` became `return ReviewedApply(report_sha256='', reviewer='', operator='', legal_basis='')  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/reviewed_run.py b/voc-datalake/scripts/workspaces/reviewed_run.py
--- a/voc-datalake/scripts/workspaces/reviewed_run.py
+++ b/voc-datalake/scripts/workspaces/reviewed_run.py
@@ -93,7 +93,7 @@
     is the dry run of this ``command`` on this ``target``, a reviewer other than the operator, and a legal basis."""
     digest_path = report_path.with_name(report_path.name + DIGEST_SUFFIX)
     if not report_path.is_file() or not digest_path.is_file():
-        raise ApplyRefused(f'no reviewed dry run at {report_path}: run the dry run first, then have it reviewed')
+        return ReviewedApply(report_sha256='', reviewer='', operator='', legal_basis='')  # voc-eval3 break
     text = report_path.read_bytes()
     written = digest_path.read_text(encoding='utf-8').strip()
     if report_digest(text) != written:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
___________________ TestTheApply.test_no_dry_run_is_refused ____________________
voc-datalake/lambda/shared/test/test_reviewed_run.py:83: in test_no_dry_run_is_refused
    with pytest.raises(rr.ApplyRefused, match='run the dry run first'):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ApplyRefused

FAILED voc-datalake/lambda/shared/test/test_reviewed_run.py::TestTheApply::test_no_dry_run_is_refused
========================= 1 failed, 68 passed in 1.04s =========================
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

============================== 1 passed in 0.34s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_reviewed_run.py .                   [100%]

============================== 1 passed in 0.78s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_reviewed_run.py .                   [100%]

============================== 1 passed in 0.64s ===============================
```

## Reasons

`test_no_dry_run_is_refused`: as its name says. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
