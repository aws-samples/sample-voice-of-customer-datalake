"""voc-retention's ``pii_silver_rewrite`` mode: the Silver versions kept while an item's name and address check was
owed, redacted once it passes (8.00.00, the owner's decision of 2026-12-27; TENETS.md D1, D5, tenet 6).

An item marked ``pii_check: pending`` holds the patterns' redaction alone until the processor's recheck passes
(shared/pii_check.py); it records since when (``pii_pending_since``). Every in-place change meanwhile (a category or
dimensions edit, a reprocess, a Data Explorer edit, a source update) kept the item as it was under Silver first
(shared/silver_provenance.py), so those versions hold that text too. The recheck's own version holds the stricter texts
(``redacted``). When the recheck redacts more it asks this worker (shared/pii_silver_rewrite.py), the one role allowed
to change ``silver/``, and one run:

1. lists the item's folder (``silver/{source}/{feedback_id}/``, a workspace's under ``ws/{ws}/``; every version,
   ``ListObjectVersions``) and reads each current version file;
2. finds the recheck's own version (its ``redacted`` stamp is the request's ``stamp_at``) and reads the stricter
   texts there, of the fields the request names and that version redacted; no version (the item and its history
   erased meanwhile): nothing to do;
3. picks the versions OWED: kept in the window (the key's time from the request's ``since``, when it gives one, to its
   ``until``), holding the item marked ``pii_check: pending``, and not redacted already (no ``redacted``: neither the
   recheck's own, nor one an earlier recheck or an earlier try of this one rewrote). A version older than the window
   (the one the marking change kept, say) is the item before it was marked: a true copy, never touched;
4. writes the record first (D5), one tombstone row ``AUDIT#tombstone#{source}`` / ``[{ws}#]{feedback_id}#pii_silver#
   {stamp_at}`` naming the fields, the window, the stamp and how many versions it rewrites, never content
   (conditional: a retry finds it written);
5. for each owed version: a NEW object beside it, its body the version's with the stricter texts in those fields
   (only the fields its item holds) and ``redacted: {fields, stamp}``, the shape the recheck's own version has
   (shared/silver_provenance.py ``redacted_version_body``), under the same time and the new body's digest
   (``If-None-Match``: the raw lake is write-once, and a retry finds it written), then every version of the old
   object deleted (``DeleteObjects``). The history keeps one redacted version per change.

Idempotent: a repeat finds the record and the new objects written and the old ones gone (or deletes what is left).
A failure waits and asks again (``tries`` + 1, at most ``MAX_TRIES``), then raises: the worker's ``Errors`` and its
failure record (lib/stacks/retention-invoke.ts) show it. Load, per request: one ``ListObjectVersions`` page per 1,000
versions of one item's folder, one ``GetObject`` per current version file, one ``PutItem``, and per owed version one
``PutObject`` and one ``DeleteObjects``. IAM (lib/stacks/retention-worker.ts): the Silver reads (``ReadSilverHistory``),
the put on the Silver prefixes (``RedactSilverVersions``), the version listing and deletes the worker held already.
"""
from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from dataclasses import replace
from typing import Any, Final

from boto3.dynamodb.conditions import Attr
from botocore.exceptions import BotoCoreError, ClientError

from jobs.retention.copies import tombstone_key
from jobs.retention.silver_history import kept_body, versions_by_key
from shared.aws import is_conditional_check_failure
from shared.logging import logger
from shared.pii_check import PII_CHECK_FIELD, PII_CHECK_PENDING
from shared.pii_silver_rewrite import MAX_TRIES, MODE, SilverRewrite, parse_rewrite, rewrite_event
from shared.silver_provenance import (
    REASON_PII_CHECK,
    SilverRedaction,
    as_key_time,
    key_time,
    redacted_version_body,
    silver_item_prefix,
    version_key,
)
from shared.timestamps import now_iso
from shared.ws_repo import WorkspaceScope

__all__ = ['MODE', 'SilverRedactionFailed', 'handle']

#: The record's store and action (never content), and its actor: no person, the deployment's own rule.
STORE: Final = 'silver'
ACTION: Final = 'pii_silver_rewrite'
ACTOR: Final = {'sub': 'voc-retention', 'kind': 'system'}
BACKOFF_SECONDS: Final = 2
MAX_BACKOFF_SECONDS: Final = 60
_ALREADY_THERE: Final = ('PreconditionFailed', '412')


class SilverRedactionFailed(RuntimeError):
    """S3 refused to delete an old version after its redacted one was written: the try fails (a retry finishes)."""


def _redacted_stamp(body: Mapping[str, Any]) -> Mapping[str, Any] | None:
    redacted = body.get('redacted')
    stamp = redacted.get('stamp') if isinstance(redacted, Mapping) else None
    return stamp if isinstance(stamp, Mapping) else None


def _stricter(bodies: Mapping[str, Mapping[str, Any]], request: SilverRewrite) -> SilverRedaction | None:
    """The stricter texts and the stamp of the recheck's own version (the module docstring, step 2), or None."""
    for body in bodies.values():
        stamp = _redacted_stamp(body)
        if stamp is None or stamp.get('updated_at') != request.stamp_at \
                or stamp.get('change_reason') != REASON_PII_CHECK:
            continue
        item, redacted = body.get('item'), body.get('redacted')
        named = redacted.get('fields') if isinstance(redacted, Mapping) else None
        if not isinstance(item, Mapping) or not isinstance(named, list):
            return None
        fields = {name: item[name] for name in request.fields if name in named and name in item}
        return SilverRedaction(fields, dict(stamp)) if fields else None
    return None


def _window(request: SilverRewrite) -> tuple[str | None, str | None]:
    """The window's bounds in a version key's time format: ``(since or None, until)``."""
    return (as_key_time(request.since) if request.since is not None else None), as_key_time(request.until)


def _owed(key: str, body: Mapping[str, Any], window: tuple[str | None, str | None]) -> bool:
    """Whether the version at ``key`` is owed the redaction (the module docstring, step 3)."""
    kept_at, (since, until) = key_time(key), window
    item = body.get('item')
    return (kept_at is not None and until is not None and (since is None or since <= kept_at) and kept_at <= until
            and 'redacted' not in body and isinstance(item, Mapping)
            and item.get(PII_CHECK_FIELD) == PII_CHECK_PENDING)


def _record(aggregates: Any, request: SilverRewrite, scope: WorkspaceScope | None, versions: int) -> None:
    """The run's record, first (D5): what it redacts and how many versions, never content; a retry finds it."""
    key = tombstone_key(request.source_platform, f'{request.feedback_id}#pii_silver#{request.stamp_at}', scope)
    row = {**key, 'feedback_id': request.feedback_id, 'source': request.source_platform, 'store': STORE,
           'mode': MODE, 'action': ACTION, 'reason': REASON_PII_CHECK, 'actor': ACTOR, 'fields': list(request.fields),
           'window_from': request.since or '', 'window_to': request.until, 'stamp_at': request.stamp_at,
           'versions': versions, 'rewritten_at': now_iso(), **({'workspace_id': scope.ws} if scope else {})}
    try:
        aggregates.put_item(Item=row, ConditionExpression=Attr('pk').not_exists())
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise


def _rewrite(s3: Any, bucket: str, prefix: str, key: str, versions: list[str], body: str) -> None:
    """The redacted version written beside the old one, then every version of the old one deleted (step 5)."""
    kept_at = key_time(key)
    if kept_at is None:
        return
    new_key = version_key(prefix, kept_at, body)
    try:
        s3.put_object(Bucket=bucket, Key=new_key, Body=body.encode('utf-8'), ContentType='application/json',
                      IfNoneMatch='*')
    except ClientError as error:
        if error.response.get('Error', {}).get('Code') not in _ALREADY_THERE:
            raise
    answer = s3.delete_objects(Bucket=bucket, Delete={
        'Objects': [{'Key': key, 'VersionId': version} for version in versions], 'Quiet': True})
    if answer.get('Errors'):
        raise SilverRedactionFailed('an old Silver version could not be deleted after its redacted one was kept')


def _run(request: SilverRewrite, scope: WorkspaceScope | None, s3: Any, bucket: str, aggregates: Any) -> dict:
    prefix = silver_item_prefix({'source_platform': request.source_platform, 'feedback_id': request.feedback_id},
                                scope)
    if prefix is None or not bucket:
        return {'status': 'ignored'}
    listed = versions_by_key(s3, bucket, prefix)
    bodies = {key: body for key in sorted(listed) if key_time(key) is not None
              for body in [kept_body(s3, bucket, key)] if body is not None}
    redaction = _stricter(bodies, request)
    if redaction is None:
        logger.info('No recheck version to copy stricter texts from: nothing redacted',
                    extra={'feedback_id': request.feedback_id})
        return {'status': 'gone', 'versions_rewritten': 0}
    window = _window(request)
    plan = [(key, rewritten) for key, body in bodies.items() if _owed(key, body, window)
            for rewritten in [redacted_version_body(body, redaction)] if rewritten is not None]
    if not plan:
        return {'status': 'nothing_owed', 'versions_rewritten': 0}
    _record(aggregates, request, scope, len(plan))
    for key, rewritten in plan:
        _rewrite(s3, bucket, prefix, key, listed[key], rewritten)
    logger.info('Silver versions kept while a name and address check was owed are redacted',
                extra={'feedback_id': request.feedback_id, 'versions': len(plan), 'fields': list(request.fields)})
    return {'status': 'rewritten', 'versions_rewritten': len(plan)}


def handle(event: Mapping[str, Any], s3: Any, bucket: str, aggregates: Any,
           reinvoke: Callable[[dict[str, Any]], Any], sleep: Callable[[float], Any] = time.sleep) -> dict[str, Any]:
    """One try of one request (the module docstring); a malformed one is ignored, logged (only our code sends one)."""
    try:
        request, scope = parse_rewrite(event)
    except ValueError as error:
        logger.error('A Silver rewrite request is malformed', extra={'error': str(error)[:200]})
        return {'status': 'ignored'}
    try:
        return _run(request, scope, s3, bucket, aggregates)
    except (ClientError, BotoCoreError, SilverRedactionFailed) as error:
        tries = request.tries + 1
        logger.warning('A Silver rewrite try failed', extra={'error_type': type(error).__name__, 'tries': tries,
                                                             'feedback_id': request.feedback_id})
        if tries >= MAX_TRIES:
            raise
        sleep(min(BACKOFF_SECONDS * 2 ** request.tries, MAX_BACKOFF_SECONDS))
        reinvoke(rewrite_event(replace(request, tries=tries), scope))
        return {'status': 'continued'}
