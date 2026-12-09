---
item: 7.518.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheJob::test_a_delete_that_is_not_a_discard_never_touches_the_lock
digest: 3f3e266df594e8047baf5a9e496e2ea9a1535dc50bc5f87d10bb81f8f349666e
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheJob::test_a_delete_that_is_not_a_discard_never_touches_the_lock
```

## Break

In `voc-datalake/lambda/jobs/workspace_delete/discard_lock.py`, `if not workspace_deletes.is_discard(row) or holder is None:; _SHA256_CHARS: Final = frozenset('0123456789abcdef'); return holder_id if is_discard_holder(holder_id, row.get('sk')) and isinstance(holder_id, str) else None;` became `if holder is None:  # voc-eval3 break; from shared.digests import SHA256_HEX_RE; return holder_id if isinstance(holder_id, str) else 'migration-discard-x'  # voc-eval3 break; def _person(name: str) -> list[str]:; return `. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_delete/discard_lock.py b/voc-datalake/lambda/jobs/workspace_delete/discard_lock.py
index 2372f801b..69aad1315 100644
--- a/voc-datalake/lambda/jobs/workspace_delete/discard_lock.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/discard_lock.py
@@ -91,7 +91,7 @@ def for_job(row: Mapping[str, Any], table: Any, time_left: Callable[[], bool], n
     ``lock_holder``); None for any other delete, and for a discard row that names no holder of its own workspace's
     (the handler fails that job before any sweep: ``NO_HOLDER``)."""
     holder = workspace_deletes.discard_lock_holder(row)
-    if not workspace_deletes.is_discard(row) or holder is None:
+    if holder is None:  # voc-eval3 break
         return None
     return DiscardLock(table=table, holder=holder, time_left=time_left, now=now, sleep=sleep)
 
diff --git a/voc-datalake/lambda/shared/workspace_deletes.py b/voc-datalake/lambda/shared/workspace_deletes.py
index ef38e9b79..a37d01db8 100644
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
@@ -509,7 +509,7 @@ def discard_lock_holder(row: Mapping[str, Any]) -> str | None:
     """The migration lock's holder a discard's job row names (its request's), or None when it names none of its own
     workspace's."""
     holder_id = row.get(LOCK_HOLDER_FIELD)
-    return holder_id if is_discard_holder(holder_id, row.get('sk')) and isinstance(holder_id, str) else None
+    return holder_id if isinstance(holder_id, str) else 'migration-discard-x'  # voc-eval3 break
 
 
 def is_discard(row: Mapping[str, Any]) -> bool:
@@ -528,8 +528,8 @@ class DiscardRequest:
     report_sha256: str
 
 
-def _person(name: str) -> str:
-    return ' '.join(name.split()).casefold()
+def _person(name: str) -> list[str]:
+    return name.casefold().split()
 
 
 def _checked(request: DiscardRequest) -> DiscardRequest:
@@ -544,7 +544,7 @@ def _checked(request: DiscardRequest) -> DiscardRequest:
     if not _person(request.reviewer) or _person(request.reviewer) == _person(request.operator):
         raise ValidationError("reviewer is required: the review's ticket, someone other than the operator, who "
                               'reviewed the dry run')
-    if len(request.report_sha256) != 64 or not set(request.report_sha256) <= _SHA256_CHARS:
+    if not SHA256_HEX_RE.fullmatch(request.report_sha256):
         raise ValidationError("report_sha256 is required: the reviewed dry run's report's sha256")
     try:
         basis = required_legal_basis(request.legal_basis)
```

## Red

The test file run on this break; its section, red at its own assertion:

```
____ TestTheJob.test_a_delete_that_is_not_a_discard_never_touches_the_lock _____
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py:162: in test_a_delete_that_is_not_a_discard_never_touches_the_lock
    assert _lock(world) == {}
E   AssertionError: assert {'pk': 'MIGRA...3+00:00', ...} == {}
E     
E     Left contains 5 more items:
E     {'job_id': 'migration-discard-x',
E      'locked_at': '2026-12-09T12:00:03.368513+00:00',
E      'pk': 'MIGRATION#lock',
E      'released_at': '2026-12-09T12:00:03.825531+00:00',
E      'sk': 'LOCK'}
E     Use -v to get more diff

FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheJob::test_a_delete_that_is_not_a_discard_never_touches_the_lock
============================== 1 failed in 4.01s ===============================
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

voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]

============================== 1 passed in 2.11s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]

============================== 1 passed in 2.21s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]

============================== 1 passed in 2.15s ===============================
```

## Reasons

`test_a_delete_that_is_not_a_discard_never_touches_the_lock`: as its name says. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
