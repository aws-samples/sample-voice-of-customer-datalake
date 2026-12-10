---
item: 7.548.00
test: voc-datalake/lambda/api/test/test_erasure_stable_id_boards.py::test_a_restart_between_unlimited_and_the_boards_keeps_the_id[unlimited failed, boards asked]
digest: 7e294660adc3cfc9edd1e72b1867aa2028a1b4b47f06eb0cf5defabc6aa7b22a
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-i/author
sha: 3fe4e1720de8947fbb9c07bf874800616e50cb44
tree: ce6e795515e61a649f60569b83625ee5d3213a41
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

7.544.00's follow-up (its review's F1).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_erasure_stable_id_boards.py::test_a_restart_between_unlimited_and_the_boards_keeps_the_id[unlimited failed, boards asked]'
```

## Break

7.548.00's fix reverted: its own change to `voc-datalake/lambda/api/settings_handler.py` (commit 3fe4e1720) applied in reverse, so a restart that switches between an unlimited erasure by email and one limited to the boards' own source gets a new id. In my scratch tree at train 44's freeze (3fe4e1720, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
index 877f75664..679a5d1d2 100644
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -116,7 +116,6 @@ from shared.exceptions import (
     ServiceUnavailableError,
     ValidationError,
 )
-from shared.feature_requests_raw import FEATURE_REQUESTS_SOURCE
 from shared.ingest_tables import table_view
 from shared.legal_basis import required_legal_basis
 from shared.logging import logger, tracer
@@ -2841,23 +2840,15 @@ def erasure_job_view(item: dict) -> dict:
     return view
 
 
-def _restart_source(field: object, source: object) -> str | None:
-    """(7.548.00) The source as a restart's lookup reads it: none, or the one named; an erasure by email limited to the
-    boards' own source (``feature_requests``) reads as unlimited, since both re-key the boards' +1s
-    (jobs/retention/boards.py ``applies``) and so must share their secret."""
-    named = source if isinstance(source, str) and source else None
-    return None if field == 'email' and named == FEATURE_REQUESTS_SOURCE else named
-
-
 def _continued_erasure(request: ErasureRequest, value_hash: str, context: WorkspaceContext | None) -> str | None:
     """(7.538.00) The erasure a restart continues: when the newest job of the same erasure (value hash, field and
-    source, ``_restart_source``'s) in the request's scope failed, its ``erasure_id`` (a row from before 7.538.00 has none: its own job id);
+    source) in the request's scope failed, its ``erasure_id`` (a row from before 7.538.00 has none: its own job id);
     None otherwise (none of the newest ``MAX_LISTED_ERASURE_JOBS``, or one completed, queued or running), so the new
     job is an erasure of its own. The list's one Query of the scope's own partition (shared/erasure_scope.py
     ``listed_jobs``)."""
-    asked = (value_hash, request.field, _restart_source(request.field, request.source))
     for job in listed_jobs(_configured_table(), context, MAX_LISTED_ERASURE_JOBS):
-        if (job.get('value_hash'), job.get('field'), _restart_source(job.get('field'), job.get('source'))) != asked:
+        if (job.get('value_hash'), job.get('field'), job.get('source') or None) != (
+                value_hash, request.field, request.source or None):
             continue
         if job.get('status') != 'failed':
             return None
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_restart_between_unlimited_and_the_boards_keeps_the_id[unlimited failed, boards asked] _
voc-datalake/lambda/api/test/test_erasure_stable_id_boards.py:37: in test_a_restart_between_unlimited_and_the_boards_keeps_the_id
    assert restarted == stable.FIRST_ID
E   AssertionError: assert 'er_01a25fd31c57' == 'er_000000000000'
E     
E     - er_000000000000
E     + er_01a25fd31c57

FAILED voc-datalake/lambda/api/test/test_erasure_stable_id_boards.py::test_a_restart_between_unlimited_and_the_boards_keeps_the_id[unlimited failed, boards asked]
========================= 2 failed, 1 passed in 0.91s ==========================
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

voc-datalake/lambda/api/test/test_erasure_stable_id_boards.py .          [100%]

============================== 1 passed in 0.76s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_erasure_stable_id_boards.py .          [100%]

============================== 1 passed in 0.77s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_erasure_stable_id_boards.py .          [100%]

============================== 1 passed in 0.72s ===============================
```

## Reasons

`test_a_restart_between_unlimited_and_the_boards_keeps_the_id`: as its name says. This case: `unlimited failed, boards asked`. Real path: the erasure route (api/settings_handler.py _continued_erasure) through POST /settings/erasure over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as the fix it proposes, here at the freeze (no pre-judge): red with its own change reverted.
