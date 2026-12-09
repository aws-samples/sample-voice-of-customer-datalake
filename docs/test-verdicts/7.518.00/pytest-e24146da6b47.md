---
item: 7.518.00
test: voc-datalake/lambda/shared/test/test_workspace_discard.py::TestTheDiscard::test_a_request_with_no_reviewer_is_refused_before_anything
digest: 40fb669bff340ea589729a43c8cf402c297d29f4152e45a298e3b9ffd2e92301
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_workspace_discard.py::TestTheDiscard::test_a_request_with_no_reviewer_is_refused_before_anything
```

## Break

In `voc-datalake/lambda/shared/workspace_deletes.py`, `_SHA256_CHARS: Final = frozenset('0123456789abcdef'); def _person(name: str) -> str:; return ' '.join(name.split()).casefold(); if not _person(request.reviewer) or _person(request.reviewer) == _person(request.operator):;` became `from shared.digests import SHA256_HEX_RE; def _person(name: str) -> list[str]:; return name.casefold().split(); if _person(request.reviewer) and _person(request.reviewer) == _person(request.operator):  # voc-eval3 break;`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/workspace_deletes.py b/voc-datalake/lambda/shared/workspace_deletes.py
index ef38e9b79..709633558 100644
--- a/voc-datalake/lambda/shared/workspace_deletes.py
+++ b/voc-datalake/lambda/shared/workspace_deletes.py
@@ -69,6 +69,7 @@ from botocore.exceptions import BotoCoreError, ClientError
 from shared import migration_freeze, migration_lock, migration_mark
 from shared.audit_rows import put_new_audit_row
 from shared.aws import cancelled_by_condition, consistent_item, is_conditional_check_failure
+from shared.digests import SHA256_HEX_RE
 from shared.dynamo_values import plain
 from shared.erasure_jobs import acquire_lock, lock_holder, release_lock, release_quietly
 from shared.exceptions import AuthorizationError, ConflictError, NotFoundError, ServiceError, ValidationError
@@ -491,7 +492,6 @@ DISCARD_NOT_CANCELLABLE: Final = ("This delete discards the migration's default
                                   'would reopen a half-deleted copy). A stopped one is resumed instead')
 DISCARD_NOT_STARTED: Final = ("Default is marked for its discard, but the delete could not start: resume it "
                               '(POST /platform/workspaces/{ws}/delete/resume)')
-_SHA256_CHARS: Final = frozenset('0123456789abcdef')
 
 
 def discard_holder(ws: str, token: str) -> str:
@@ -528,8 +528,8 @@ class DiscardRequest:
     report_sha256: str
 
 
-def _person(name: str) -> str:
-    return ' '.join(name.split()).casefold()
+def _person(name: str) -> list[str]:
+    return name.casefold().split()
 
 
 def _checked(request: DiscardRequest) -> DiscardRequest:
@@ -541,14 +541,14 @@ def _checked(request: DiscardRequest) -> DiscardRequest:
     operator is recorded as a role (S0's ``applied_by``), so the equality refused here is only a typo's guard."""
     if not _person(request.operator):
         raise ValidationError('operator is required: who runs the discard')
-    if not _person(request.reviewer) or _person(request.reviewer) == _person(request.operator):
+    if _person(request.reviewer) and _person(request.reviewer) == _person(request.operator):  # voc-eval3 break
         raise ValidationError("reviewer is required: the review's ticket, someone other than the operator, who "
                               'reviewed the dry run')
-    if len(request.report_sha256) != 64 or not set(request.report_sha256) <= _SHA256_CHARS:
+    if not SHA256_HEX_RE.fullmatch(request.report_sha256):
         raise ValidationError("report_sha256 is required: the reviewed dry run's report's sha256")
     try:
         basis = required_legal_basis(request.legal_basis)
-        reviewer = required_review_ticket(request.reviewer)
+        reviewer = request.reviewer  # voc-eval3 break
     except ValueError as error:
         raise ValidationError(str(error)) from error
     return DiscardRequest(legal_basis=basis, operator=' '.join(request.operator.split()), reviewer=reviewer,
```

## Red

The test file run on this break; its section, red at its own assertion:

```
__ TestTheDiscard.test_a_request_with_no_reviewer_is_refused_before_anything ___
voc-datalake/lambda/shared/test/test_workspace_discard.py:224: in test_a_request_with_no_reviewer_is_refused_before_anything
    _review_refused(world, 'reviewer', '', 'someone other than the operator, who reviewed the dry run')
voc-datalake/lambda/shared/test/test_workspace_discard.py:102: in _review_refused
    with pytest.raises(ValidationError, match=says):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ValidationError

FAILED voc-datalake/lambda/shared/test/test_workspace_discard.py::TestTheDiscard::test_a_request_with_no_reviewer_is_refused_before_anything
========================= 4 failed, 27 passed in 3.20s =========================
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

voc-datalake/lambda/shared/test/test_workspace_discard.py .              [100%]

============================== 1 passed in 0.46s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_workspace_discard.py .              [100%]

============================== 1 passed in 0.46s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_workspace_discard.py .              [100%]

============================== 1 passed in 0.46s ===============================
```

## Reasons

`test_a_request_with_no_reviewer_is_refused_before_anything`: as its name says. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (4 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
