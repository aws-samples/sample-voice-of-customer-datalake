---
item: 7.518.00
test: voc-datalake/lambda/shared/test/test_reviewed_run.py::TestTheApply::test_a_reviewer_that_is_not_a_review_ticket_is_refused_it_stays_on_kept_rows[Blake Doe]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_reviewed_run.py::TestTheApply::test_a_reviewer_that_is_not_a_review_ticket_is_refused_it_stays_on_kept_rows[Blake Doe]'
```

## Break

In `voc-datalake/lambda/shared/legal_basis.py`, `if REVIEW_TICKET.fullmatch(text) is None:` became `if False:  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/legal_basis.py b/voc-datalake/lambda/shared/legal_basis.py
--- a/voc-datalake/lambda/shared/legal_basis.py
+++ b/voc-datalake/lambda/shared/legal_basis.py
@@ -36,7 +36,7 @@
     """``value`` trimmed when it is a review's ticket id (``REVIEW_TICKET``, for example ``CR-1234``); ValueError
     otherwise, saying to give the ticket, not a name."""
     text = value.strip() if isinstance(value, str) else ''
-    if REVIEW_TICKET.fullmatch(text) is None:
+    if False:  # voc-eval3 break
         raise ValueError(f"{what} is the review's ticket id (for example CR-1234), never a person's name: it is kept "
                          'on permanent audit rows')
     return text
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ TestTheApply.test_a_reviewer_that_is_not_a_review_ticket_is_refused_it_stays_on_kept_rows[Blake Doe] _
voc-datalake/lambda/shared/test/test_reviewed_run.py:144: in test_a_reviewer_that_is_not_a_review_ticket_is_refused_it_stays_on_kept_rows
    with pytest.raises(rr.ApplyRefused, match="the review's ticket id"):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ApplyRefused

FAILED voc-datalake/lambda/shared/test/test_reviewed_run.py::TestTheApply::test_a_reviewer_that_is_not_a_review_ticket_is_refused_it_stays_on_kept_rows[Blake Doe]
========================= 7 failed, 93 passed in 4.15s =========================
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

============================== 1 passed in 0.32s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_reviewed_run.py .                   [100%]

============================== 1 passed in 0.32s ===============================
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

`test_a_reviewer_that_is_not_a_review_ticket_is_refused_it_stays_on_kept_rows`: as its name says. This case: `Blake Doe`. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (7 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
