---
item: 7.518.00
test: voc-datalake/lambda/shared/test/test_reviewed_run.py::TestTheApply::test_no_dry_run_is_refused
digest: 5f7e97d84a5e5f27db8d8c40e5be780884144d26577b82ef409eb02c516adffc
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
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
     # Hex in either case on both sides (the ticket's and the file's), compared folded: one rule for the two.
     written = digest_path.read_text(encoding='utf-8').strip().casefold()
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_reviewed_run.py F                   [100%]
voc-datalake/lambda/shared/test/test_reviewed_run.py:83: in test_no_dry_run_is_refused
E   Failed: DID NOT RAISE ApplyRefused
FAILED voc-datalake/lambda/shared/test/test_reviewed_run.py::TestTheApply::test_no_dry_run_is_refused
========================= 1 failed, 1 warning in 0.35s =========================
```

## Green

After `reviewed_run.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_reviewed_run.py .                   [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_reviewed_run.py .                   [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_reviewed_run.py .                   [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_no_dry_run_is_refused`: as its name says. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.518.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
