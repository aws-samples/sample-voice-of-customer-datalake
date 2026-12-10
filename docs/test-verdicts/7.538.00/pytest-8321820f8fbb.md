---
item: 7.538.00
test: voc-datalake/lambda/api/test/test_erasure_stable_id.py::TestARestart::test_of_a_job_from_before_takes_that_jobs_own_id[deployment]
digest: bc568b16b2160cd10958b31da5701fc0734295b1755427bf4962e40cfefb7bf1
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-i/author
sha: 37139a4a83e6eec2ff176910fd5bbbbb97d55724
tree: 0531b4c53ac919973ba925cff6e893fb645e8f95
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A stable erasure id that a restart reuses, and the re-key secret in a row of its own that lives at most 30 days past its last use (decided 2026-12-10).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_erasure_stable_id.py::TestARestart::test_of_a_job_from_before_takes_that_jobs_own_id[deployment]'
```

## Break

7.538.00's fix reverted: its own change to the six production files (api/settings_handler.py, jobs/retention/boards.py, handler.py, runs.py, shared/retention.py, scripts/workspaces/migration_feature_boards.py; commit 37139a4a8) applied in reverse, so a restart keys under a new id and the secret lives on the job row again. In my scratch tree at train 40's freeze (37139a4a8, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
index 679a5d1d2..35c97c550 100644
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -143,7 +143,6 @@ from shared.request_body import json_body_value, json_object_body, reject_unknow
 from shared.request_workspace import request_workspace, require_settings_admin, require_workspace_writer
 from shared.retention import (
     ERASE_FIELDS,
-    ERASURE_ID_RE,
     ERASURE_JOB_COUNTERS,
     ERASURE_JOB_PK,
     ERASURE_JOB_PREFIX,
@@ -2669,8 +2668,6 @@ MAX_ERASURE_VALUE_CHARS = 1_000
 MAX_LISTED_ERASURE_JOBS = 20
 ERASURE_VIEW_FIELDS = (
     'job_id', 'status', 'field', 'source', 'value_hash', 'legal_basis', 'deleted_items', 'deleted_objects',
-    # 7.538.00: the erasure the job runs (its own id, or the failed job's a restart continues).
-    'erasure_id',
     'started_by', 'created_at', 'finished_at', 'error', 'phase', 'progress_at',
     # 7.332.00: a running job waiting for the migration lock (`migration_lock`, on the row since 7.316.00:
     # jobs/retention/runs.py `note_waiting`).
@@ -2840,33 +2837,13 @@ def erasure_job_view(item: dict) -> dict:
     return view
 
 
-def _continued_erasure(request: ErasureRequest, value_hash: str, context: WorkspaceContext | None) -> str | None:
-    """(7.538.00) The erasure a restart continues: when the newest job of the same erasure (value hash, field and
-    source) in the request's scope failed, its ``erasure_id`` (a row from before 7.538.00 has none: its own job id);
-    None otherwise (none of the newest ``MAX_LISTED_ERASURE_JOBS``, or one completed, queued or running), so the new
-    job is an erasure of its own. The list's one Query of the scope's own partition (shared/erasure_scope.py
-    ``listed_jobs``)."""
-    for job in listed_jobs(_configured_table(), context, MAX_LISTED_ERASURE_JOBS):
-        if (job.get('value_hash'), job.get('field'), job.get('source') or None) != (
-                value_hash, request.field, request.source or None):
-            continue
-        if job.get('status') != 'failed':
-            return None
-        carried = job.get('erasure_id') or job.get('job_id')
-        return carried if isinstance(carried, str) and ERASURE_ID_RE.match(carried) else None
-    return None
-
-
 def _new_erasure_job(request: ErasureRequest, event: dict, context: WorkspaceContext | None) -> dict:
     now = datetime.now(UTC)
     job_id = f'{ERASURE_JOB_PREFIX}{int(now.timestamp() * 1000):012x}'
-    value_hash = sha256_hex(request.value)
     item = {
         'pk': ERASURE_JOB_PK, 'sk': job_id, 'job_id': job_id, 'status': 'queued', 'field': request.field,
-        'value_hash': value_hash, 'legal_basis': request.legal_basis, 'deleted_items': 0,
+        'value_hash': sha256_hex(request.value), 'legal_basis': request.legal_basis, 'deleted_items': 0,
         'deleted_objects': 0, 'started_by': _caller_label(event), 'created_at': now.isoformat(),
-        # 7.538.00: the erasure this job runs, kept by a restart (``_continued_erasure``), else this job's own id.
-        'erasure_id': _continued_erasure(request, value_hash, context) or job_id,
     }
     # Who to tell when the job ends (shared/job_notices.py); never in the job view (ERASURE_VIEW_FIELDS).
     starter_sub = get_caller_subject(event)
diff --git a/voc-datalake/lambda/jobs/retention/boards.py b/voc-datalake/lambda/jobs/retention/boards.py
index 5f9e91013..f1974b34c 100644
--- a/voc-datalake/lambda/jobs/retention/boards.py
+++ b/voc-datalake/lambda/jobs/retention/boards.py
@@ -315,12 +315,14 @@ def job_tombstone(run: Mapping[str, Any], row: Mapping[str, Any], now: str, fiel
 
 def erasure_key_id(run: Mapping[str, Any]) -> bytes:
     """The ONE input that makes a re-keyed +1's new id the erasure's (shared/feature_requests_store.py
-    ``erased_support_id``'s key, with the request's id and the +1's old id): the erasure's own secret, which every
-    claim of each of its jobs takes from its row (runs.py ``take_rekey_key``, ``REKEY_KEY_FIELD``, 7.538.00), so every
-    place the job walks, every retry or resume of it and a restart of the erasure (the same erasure id,
-    api/settings_handler.py ``_continued_erasure``) key alike. ValueError when the run holds none, or one that is not 32
-    bytes of hex: never a guessable key. The secret lives at most 30 days past its last use: a completed job removes it
-    (runs.py ``spend_rekey_key``), voc-aggregates' TTL one unused for that long."""
+    ``erased_support_id``'s key, with the request's id and the +1's old id): the job's own secret, which its first
+    claim set on its job row and every claim reads back (runs.py ``claim_erasure_job``, ``REKEY_KEY_FIELD``), so
+    every place the job walks and every retry or resume of it key alike. ValueError when the run holds none, or one
+    that is not 32 bytes of hex: never a guessable key. An erasure started again after a partial failure is a new job
+    with a new secret (api/settings_handler.py ``_new_erasure_job``), so its keys differ (migration_feature_boards.py
+    names that case); the planned stable erasure id must carry this secret across such a restart, and only
+    this function then changes, to read it from there. The secret lives only while its job is unfinished: the write
+    that ends the job, completed or failed, removes it (runs.py ``finish_erasure_job`` ``drop_rekey_key``)."""
     secret = run.get(REKEY_KEY_FIELD)
     try:
         key = bytes.fromhex(secret) if isinstance(secret, str) else b''
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
index 039e3a187..d30ec7208 100644
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -193,7 +193,6 @@ from jobs.retention.runs import (
     RADAR_WORKSPACES,
     carried_state,
     claim_erasure_job,
-    erasure_of,
     finish_erasure_job,
     job_scope,
     new_run,
@@ -201,8 +200,6 @@ from jobs.retention.runs import (
     note_waiting,
     optional_counts,
     record_progress,
-    spend_rekey_key,
-    take_rekey_key,
     walk_scope,
     write_audit,
 )
@@ -517,17 +514,15 @@ def _erase_setup(aggregates_table: Any, event: dict[str, Any], run: dict[str, An
     run.update(job_id=job_id, field=job.get('field'), source=job.get('source') or None,
                value_hash=job.get('value_hash'), legal_basis=legal_basis_or_legacy(job.get('legal_basis')),
                started_by_sub=job.get('started_by_sub'))
+    # The job's own secret, read back from its row at every claim (runs.py ``claim_erasure_job``: set once): the key of
+    # each re-keyed +1's new id (boards.py ``erasure_key_id``). In this invocation's memory only: no hand-over event,
+    # audit row or answer carries it.
+    run[retention.REKEY_KEY_FIELD] = job.get(retention.REKEY_KEY_FIELD)
     if job.get('value_hash') != sha256_hex(value):
         raise ValueError('The erasure value does not match the job')
     scope = _named_workspace(job, workspaces, aggregates_table)
     if (scope.ws if scope else None) != (partition.ws if partition else None):
         raise ValueError('The job row names another workspace than its partition')
-    # The erasure's own secret (7.538.00: its row beside the job's, runs.py ``take_rekey_key``, the same for a restart),
-    # taken at every claim of a job checked above, its ttl pushed on: the key of each re-keyed +1's new id (boards.py
-    # ``erasure_key_id``). In this invocation's memory only: no hand-over event, audit row or answer carries it. A job
-    # whose secret is gone fails here by name (``RekeyKeyGone``).
-    run['erasure_id'] = erasure_of(job)
-    run[retention.REKEY_KEY_FIELD] = take_rekey_key(aggregates_table, partition, job, datetime.now(UTC))
     if scope is None and run.get(AS_DEPLOYMENT_OF):
         raise ValueError("The deployment's own job was carried as a default's")   # only a default's job flips
     if scope is not None and _as_the_deployment(run, scope, workspaces):
@@ -1350,11 +1345,9 @@ _PHASE_RUNNERS: Final[dict[str, Callable[[Walk, dict | None], dict | None]]] = {
 def _finish(aggregates_table: Any, run: dict[str, Any], status: str, error: str | None = None) -> dict:
     finished = True
     if run.get('job_id'):
-        # A 7.535.00 job row's own secret goes in the same write (runs.finish_erasure_job), completed or failed; the
-        # erasure's own (7.538.00) goes once it completed, and stays for a restart after a failure (its ttl bounds it).
+        # A finished job's re-key secret goes in the same write (runs.finish_erasure_job), completed or failed: a
+        # failed job is never claimed again and a restart is a new job, so nothing would read a kept one.
         finished = finish_erasure_job(aggregates_table, run, status, error, drop_rekey_key=True)
-        if finished and status == STATUS_COMPLETED:
-            spend_rekey_key(aggregates_table, run, datetime.now(UTC))
         # Completed or failed: the next erasure of this source may start (each release frees only its own job's lock).
         _whole_source_lock_call(aggregates_table, run, release_source_lock, 'release')
         _workspace_lock_call(aggregates_table, run, release_workspace_lock, 'release')
diff --git a/voc-datalake/lambda/jobs/retention/runs.py b/voc-datalake/lambda/jobs/retention/runs.py
index e157159a6..0d1fbc53e 100644
--- a/voc-datalake/lambda/jobs/retention/runs.py
+++ b/voc-datalake/lambda/jobs/retention/runs.py
@@ -11,12 +11,10 @@ moving while the job runs, and closed with the outcome; closing it tells the adm
 
 from __future__ import annotations
 
-import re
 import secrets
 import time
 import uuid
 from collections.abc import Mapping
-from datetime import datetime, timedelta
 from typing import Any, Final
 
 from botocore.exceptions import ClientError
@@ -25,14 +23,13 @@ from jobs.retention import registries
 from jobs.retention.exports import ERASED_WORKSPACES
 from shared import job_notices
 from shared.aws import is_conditional_check_failure
-from shared.erasure_jobs import job_key, job_partition
+from shared.erasure_jobs import job_key
 from shared.ingest_tables import table_view
 from shared.logging import logger
 from shared.retention import (
     AGENT_MEMORY_NOT_ERASED_COUNTER,
     BOARD_BALLOTS_NOT_ERASED_COUNTER,
     ENGINEERING_RUNS_UNDER_WAY_COUNTER,
-    ERASURE_ID_RE,
     ERASURE_JOB_COUNTERS,
     ERASURE_OPTIONAL_COUNTERS,
     GUARD_MALFORMED_COUNTER,
@@ -402,16 +399,23 @@ _UNFINISHED_JOB: Final = 'attribute_exists(pk) AND #status IN (:queued, :running
 
 def claim_erasure_job(aggregates_table: Any, job_id: str, scope: WorkspaceScope | None = None) -> dict[str, Any] | None:
     """The job ``job_id`` in ``scope``'s job partition (the deployment's ``JOB#erasure`` for None), marked running;
-    None when it is missing or already finished. Its re-key secret is the erasure's own row's (``take_rekey_key``,
-    7.538.00), never the job row's."""
+    None when it is missing or already finished.
+
+    The first claim also gives the row its secret (``REKEY_KEY_FIELD``: 32 random bytes, hex), set only if absent,
+    so every later claim of the same job (each hand-over's, a resumed invocation's) reads the same one back: the key
+    of every +1 the job re-keys (boards.py ``erasure_key_id``), in every place it walks. It stays on the row only:
+    never in the job's view (the settings API's allow-list), its audit row (``_AUDIT_OPTIONAL``), a hand-over's
+    event (``carried_state``) or a workspace's export of its job rows."""
     table, key = table_view(scope, aggregates_table), job_key(job_id, scope)
     try:
         response = table.update_item(
             key,
-            UpdateExpression='SET #status = :running, started_at = if_not_exists(started_at, :now)',
+            UpdateExpression=('SET #status = :running, started_at = if_not_exists(started_at, :now), '
+                              '#secret = if_not_exists(#secret, :secret)'),
             ConditionExpression=_UNFINISHED_JOB,
-            ExpressionAttributeNames={'#status': 'status'},
-            ExpressionAttributeValues={':running': STATUS_RUNNING, ':queued': STATUS_QUEUED, ':now': now_iso()},
+            ExpressionAttributeNames={'#status': 'status', '#secret': REKEY_KEY_FIELD},
+            ExpressionAttributeValues={':running': STATUS_RUNNING, ':queued': STATUS_QUEUED, ':now': now_iso(),
+                                       ':secret': secrets.token_bytes(32).hex()},
             ReturnValues='ALL_NEW',
         )
     except ClientError as e:
@@ -421,113 +425,6 @@ def claim_erasure_job(aggregates_table: Any, job_id: str, scope: WorkspaceScope
     return response.get('Attributes')
 
 
-#: (7.538.00) An erasure's re-key secret has a row of its own beside its jobs, ``{job partition, REKEY#<erasure_id>}``
-#: (the job list's and the export's ``er_`` prefix never reads it), holding the secret (``REKEY_KEY_FIELD``) and its
-#: ``ttl`` only; the job row says it took one (``REKEY_TAKEN``). Every claim pushes the ``ttl`` ``REKEY_LIFETIME`` on, so
-#: voc-aggregates' TTL removes a secret no job used for that long: an erasure never restarted, a job never finished.
-REKEY_ROW_PREFIX: Final = 'REKEY#'
-REKEY_TAKEN: Final = 'erasure_secret_taken'
-REKEY_LIFETIME: Final = timedelta(days=30)
-_SECRET_HEX_RE: Final = re.compile(r'\A[0-9a-f]{64}\Z')
-
-
-class RekeyKeyGone(RuntimeError):
-    """A job that took its erasure's re-key secret finds its row gone (voc-aggregates' TTL took it, unused for
-    ``REKEY_LIFETIME``): the job fails by name, never re-keying under a new secret, which would key its +1s apart from
-    those it already re-keyed. An admin starts the erasure again: its +1s re-keyed before keep their keys."""
-
-
-def erasure_of(job: Mapping[str, Any]) -> str:
-    """The erasure a job runs: its row's ``erasure_id`` (api/settings_handler.py, kept by a restart), or its own job id
-    (a row from before 7.538.00)."""
-    erasure = job.get('erasure_id')
-    return erasure if isinstance(erasure, str) and ERASURE_ID_RE.match(erasure) else str(job.get('job_id') or job['sk'])
-
-
-def _rekey_row(erasure_id: str, scope: WorkspaceScope | None) -> dict[str, str]:
-    return {'pk': job_partition(scope), 'sk': f'{REKEY_ROW_PREFIX}{erasure_id}'}
-
-
-def take_rekey_key(aggregates_table: Any, scope: WorkspaceScope | None, job: Mapping[str, Any], now: datetime) -> str:
-    """The re-key secret of the erasure ``job`` (just claimed) runs, its row's ``ttl`` pushed ``REKEY_LIFETIME`` past
-    ``now``. A job that has not taken one yet makes it when none is live (32 random bytes, hex; a 7.535.00 job row's own
-    ``rekey_key`` seeds it, so a job under way across the deploy keys alike), so a restart (the same erasure) takes the
-    one its failed job left; then the job row says it took one. A job that took one and finds the row gone fails
-    (``RekeyKeyGone``)."""
-    table = table_view(scope, aggregates_table)
-    key = _rekey_row(erasure_of(job), scope)
-    ttl = int((now + REKEY_LIFETIME).timestamp())
-    secret = _live_secret(table, key, ttl, now)
-    if job.get(REKEY_TAKEN) is True:
-        if secret is None:
-            raise RekeyKeyGone('the erasure\'s re-key secret is gone')
-        return secret
-    if secret is None:
-        secret = _new_secret(table, key, job, ttl, now)
-    try:
-        table.update_item(job_key(str(job.get('job_id') or job['sk']), scope), UpdateExpression='SET #taken = :yes',
-                          ConditionExpression=_UNFINISHED_JOB,
-                          ExpressionAttributeNames={'#taken': REKEY_TAKEN, '#status': 'status'},
-                          ExpressionAttributeValues={':yes': True, ':queued': STATUS_QUEUED, ':running': STATUS_RUNNING})
-    except ClientError as e:
-        if not is_conditional_check_failure(e):
-            raise   # (a job that finished meanwhile: nothing more is keyed under it)
-    return secret
-
-
-def _new_secret(table: Any, key: dict[str, str], job: Mapping[str, Any], ttl: int, now: datetime) -> str:
-    """None live (none yet, or one past its ttl): this job's (a 7.535.00 job row's own, else 32 random bytes), put
-    only while none is live, so of two first claims at once (a duplicated delivery) the second reads the first's."""
-    legacy = job.get(REKEY_KEY_FIELD)
-    secret = legacy if isinstance(legacy, str) and _SECRET_HEX_RE.match(legacy) else secrets.token_bytes(32).hex()
-    try:
-        table.update_item(key, UpdateExpression='SET #secret = :seed, #ttl = :ttl',
-                          ConditionExpression='attribute_not_exists(#secret) OR #ttl <= :now',
-                          ExpressionAttributeNames={'#secret': REKEY_KEY_FIELD, '#ttl': 'ttl'},
-                          ExpressionAttributeValues={':seed': secret, ':ttl': ttl, ':now': int(now.timestamp())})
-    except ClientError as e:
-        if not is_conditional_check_failure(e):
-            raise
-        live = _live_secret(table, key, ttl, now)   # (another claim put one meanwhile: that one)
-        if live is None:
-            raise RekeyKeyGone('the erasure\'s re-key secret changed while it was taken') from e
-        return live
-    return secret
-
-
-def _live_secret(table: Any, key: dict[str, str], ttl: int, now: datetime) -> str | None:
-    """The secret at ``key``, its ``ttl`` pushed to ``ttl``, while it is live; None when there is none or it is past
-    its ``ttl`` (voc-aggregates' TTL deletes some time after: such a secret is never read again)."""
-    try:
-        response = table.update_item(key, UpdateExpression='SET #ttl = :ttl',
-                                     ConditionExpression='attribute_exists(#secret) AND #ttl > :now',
-                                     ExpressionAttributeNames={'#secret': REKEY_KEY_FIELD, '#ttl': 'ttl'},
-                                     ExpressionAttributeValues={':ttl': ttl, ':now': int(now.timestamp())},
-                                     ReturnValues='ALL_NEW')
-    except ClientError as e:
-        if is_conditional_check_failure(e):
-            return None
-        raise
-    return str(response['Attributes'][REKEY_KEY_FIELD])
-
-
-def spend_rekey_key(aggregates_table: Any, run: Mapping[str, Any], now: datetime) -> None:
-    """A completed job's erasure is done: its secret is REMOVEd at once and its row's ``ttl`` set to ``now``, for the
-    TTL to remove the rest (an UpdateItem: voc-retention deletes nothing in the job partitions, which hold the erasure
-    job rows D5 keeps). A row already gone is left so (never one made); any other fault is logged by type and left to
-    the ``ttl`` (the job's outcome is written already)."""
-    scope = job_scope(run)
-    try:
-        table_view(scope, aggregates_table).update_item(
-            _rekey_row(erasure_of(run), scope), UpdateExpression='REMOVE #secret SET #ttl = :now',
-            ConditionExpression='attribute_exists(pk)', ExpressionAttributeNames={'#secret': REKEY_KEY_FIELD, '#ttl': 'ttl'},
-            ExpressionAttributeValues={':now': int(now.timestamp())})
-    except ClientError as e:
-        if not is_conditional_check_failure(e):
-            logger.warning('Could not remove the erasure\'s re-key secret; its ttl removes it',
-                           extra={'error_type': type(e).__name__})
-
-
 def _counter_sets(run: Mapping[str, Any]) -> tuple[str, dict[str, Any]]:
     """``SET`` clauses and values for the job's moving counters."""
     counts = {**{counter: run[counter] for counter in ERASURE_JOB_COUNTERS}, **optional_counts(run)}
@@ -539,10 +436,11 @@ def finish_erasure_job(aggregates_table: Any, run: Mapping[str, Any], status: st
                        drop_rekey_key: bool = False) -> bool:
     """Record the job's outcome and counts (the row keeps its value_hash, never the value); whether it was written.
 
-    ``drop_rekey_key`` (the handler's, for every job it ends, completed or failed): the same write REMOVEs a 7.535.00
-    job row's own re-key secret (``REKEY_KEY_FIELD``): beside ``value_hash`` anyone who could read this row and knew the
-    address could rebuild a re-keyed +1's id. Since 7.538.00 no claim puts one there: the erasure's own row holds it
-    (``take_rekey_key``), which a completed job spends (``spend_rekey_key``) and a failed one leaves for a restart.
+    ``drop_rekey_key`` (the handler's, for every job it ends, completed or failed): the same write REMOVEs the job's
+    re-key secret (``REKEY_KEY_FIELD``). It lives only while the job is unfinished: with ``value_hash`` beside it, anyone
+    who could read this row and knew the address could rebuild a re-keyed +1's id, so a finished job keeps none. A failed
+    job is never claimed again (``claim_erasure_job`` takes only queued or running) and a restart is a new job, so a kept
+    secret would serve nothing; the planned stable erasure id will carry it to a restart in the same write.
 
     A workspace job's row (``run['workspace_id']``) is written only while it is unfinished (``_UNFINISHED_JOB``):
     when it already reads completed or failed (or is gone), the outcome is logged and dropped, nobody is told, and
diff --git a/voc-datalake/lambda/shared/retention.py b/voc-datalake/lambda/shared/retention.py
index a09a4dcc2..8b243d4ae 100644
--- a/voc-datalake/lambda/shared/retention.py
+++ b/voc-datalake/lambda/shared/retention.py
@@ -92,7 +92,6 @@ SHA-256 (``value_hash``, ``shared.digests.sha256_hex``).
 
 from __future__ import annotations
 
-import re
 from collections.abc import Callable, Mapping
 from dataclasses import dataclass
 from datetime import date, timedelta
@@ -158,12 +157,9 @@ NAMED_ERASE_FIELDS: Final = (*WORKSPACE_ERASE_FIELDS, SOURCE_FIELD)
 ERASURE_JOB_PK: Final = 'JOB#erasure'
 # Every job row's ``sk`` (and ``job_id``) starts with this; the partition's lock rows do not.
 ERASURE_JOB_PREFIX: Final = 'er_'
-# (7.538.00) A job id's shape, which every erasure id has (a fresh erasure's is its own job id).
-ERASURE_ID_RE: Final = re.compile(rf'\A{ERASURE_JOB_PREFIX}[0-9a-f]{{12}}\Z')
-# An erasure's own secret (32 random bytes as hex): since 7.538.00 in a row of its own beside its jobs
-# (jobs/retention/runs.py ``take_rekey_key``), the key of every re-keyed +1's new id
-# (shared/feature_requests_store.py ``erased_support_id``). Never in a job's view, its audit row, a tombstone, a log or
-# an export.
+# An erasure job row's own secret (32 random bytes as hex), set once by the worker's first claim and kept for the
+# job's whole run: the key of every re-keyed +1's new id (shared/feature_requests_store.py ``erased_support_id``).
+# Never in a job's view, its audit row, a tombstone, a log or an export.
 REKEY_KEY_FIELD: Final = 'rekey_key'
 _EMAIL_PATHS: Final = ('metadata.email', 'metadata.submitter_email')
 FEEDBACK_SK_PREFIX: Final = 'FEEDBACK#'
diff --git a/voc-datalake/scripts/workspaces/migration_feature_boards.py b/voc-datalake/scripts/workspaces/migration_feature_boards.py
index 848bf353d..a822ff539 100644
--- a/voc-datalake/scripts/workspaces/migration_feature_boards.py
+++ b/voc-datalake/scripts/workspaces/migration_feature_boards.py
@@ -73,10 +73,11 @@ scripts/workspaces/migrate_copy.py's; this module holds the decisions.
   workspace's ``{ws}#{id}``), since both places' +1s now share the id; one job's tries share it too, so a page read
   again before a +1's re-key leaves one tombstone. Two +1s of one person on one request (an old random id beside an
   address-derived one) have two old ids, so two new ones.
-- **An erasure restarted under a new job** keeps the failed job's erasure id since 7.538.00
-  (api/settings_handler.py ``_continued_erasure``), so its secret (jobs/retention/runs.py ``take_rekey_key``), and
-  re-keys alike. **Named, not fixed:** one started again more than 30 days after the secret's last use, or after a
-  job that failed under 7.535.00 (whose failing write dropped the secret), gets a new secret. If the first job re-keyed the deployment's +1 and the second re-keys default's copy, the two
+- **Named, not fixed: an erasure restarted under a new job** (closed by a planned stable erasure id,
+  which must carry the job's secret across the restart, and which only ``erasure_key_id`` will read). An erasure
+  started again after a partial failure (``SupportKeptChanging``, or any stop its row says to start it again after)
+  is a new job, with a new secret (api/settings_handler.py ``_new_erasure_job``, jobs/retention/runs.py
+  ``claim_erasure_job``). If the first job re-keyed the deployment's +1 and the second re-keys default's copy, the two
   keys differ: the delta copies the deployment's +1 under the first key, and delta-gone then finds default's other
   copy pointing at a source the deployment does not hold, a ``feedback_boards`` copy, which no policy places
   (``GONE_UNPLACED``): M3 refuses ``delta_gone_unplaced`` by name and deletes nothing, so no double count passes the
```

## Red

The test file run on this break; its section, red at its own assertion:

```
__ TestARestart.test_of_a_job_from_before_takes_that_jobs_own_id[deployment] ___
voc-datalake/lambda/api/test/test_erasure_stable_id.py:63: in test_of_a_job_from_before_takes_that_jobs_own_id
    assert _started(route, ws, EMAIL)['erasure_id'] == FAILED_ID
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   KeyError: 'erasure_id'

FAILED voc-datalake/lambda/api/test/test_erasure_stable_id.py::TestARestart::test_of_a_job_from_before_takes_that_jobs_own_id[deployment]
============================== 38 failed in 5.22s ==============================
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

voc-datalake/lambda/api/test/test_erasure_stable_id.py .                 [100%]

============================== 1 passed in 0.79s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_erasure_stable_id.py .                 [100%]

============================== 1 passed in 0.78s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_erasure_stable_id.py .                 [100%]

============================== 1 passed in 0.80s ===============================
```

## Reasons

`test_of_a_job_from_before_takes_that_jobs_own_id`: as its name says. This case: `deployment`. Real path: the erasure route (api/settings_handler.py) and voc-retention's job (jobs/retention/runs.py take_rekey_key, spend_rekey_key, handler.py) through their handlers over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (38 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as the fix it proposes: its regression tests red with its own change reverted; the key row's own unit tests, which the revert removes, each red on a break of its rule. Pre-judged GO by me on 75c05cd9f (voc-lead.md 10:4x).
