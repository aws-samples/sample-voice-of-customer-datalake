"""voc-retention's ``pii_silver_rewrite`` mode: the Silver versions kept while an item's name and address check was
owed, each checked strictly on its own text once the check passes (8.00.00, the owner's decision of 2026-12-27;
TENETS.md D1, D5, tenet 6).

An item marked ``pii_check: pending`` holds the patterns' redaction alone until the processor's recheck passes
(shared/pii_check.py); it records since when (``pii_pending_since``). Every in-place change meanwhile (a category or
dimensions edit, a reprocess, a Data Explorer edit, a source update) kept the item as it was under Silver first
(shared/silver_provenance.py), so those versions hold names the source's policy forbids, and each may hold texts of
its own (an older summary, an earlier text) the recheck never read. When the recheck redacts more it asks this worker
(shared/pii_silver_rewrite.py), the one role allowed to change ``silver/``, and one try:

1. lists the item's folder (``silver/{source}/{feedback_id}/``, a workspace's under ``ws/{ws}/``; every version,
   ``ListObjectVersions``) and reads each current version file;
2. finds the recheck's own version (its ``redacted`` stamp is the request's ``stamp_at``) and takes its stamp; no
   version (the item and its history erased meanwhile): nothing to do;
3. picks the versions OWED: kept in the window (the key's time from the request's ``since``, when it gives one, to its
   ``until``), holding the item marked ``pii_check: pending``, and not redacted already (no ``redacted``: neither the
   recheck's own, nor one an earlier recheck or an earlier try of this one rewrote). A version older than the window
   (the one the marking change kept, say) is the item before it was marked: a true copy, never touched;
4. runs the recheck's own strict redaction over EACH owed version's own item (shared/pii_recheck.py
   ``rechecked_fields``: every text the source policy redacts, the customer's text, title and metadata and the
   enrichment's derived texts, through the patterns and Comprehend, shared/pii_redaction.py, and, for a source whose
   profile opted in, ``pii_llm``, the model's pass, shared/pii_llm.py), never copying the recheck's texts. The
   model is the enrichment surface's built-in one, pinned (``silver_model_call``): the role holds that line's grant
   alone (lib/stacks/retention-silver-pii.ts). A version whose pass fails (Comprehend or the model, or the entity
   pass off) is left as it was; a version the pass changes nothing in stays as it was kept;
5. writes the try's record first (D5), one tombstone row ``AUDIT#tombstone#{source}`` / ``[{ws}#]{feedback_id}#
   pii_silver#{stamp_at}#{try}`` naming the fields it changes, the window, the stamp, how many versions it rewrites
   and how many it left, never content (conditional: a repeat of the same try finds it written);
6. for each changed version: a NEW object beside it, its body the version's with its own redacted texts in the fields
   the pass changed and ``redacted: {fields, stamp}`` naming those fields (shared/silver_provenance.py
   ``redacted_version_body``), under the same time and the new body's digest (``If-None-Match``: the raw lake is
   write-once, and a retry finds it written), then every version of the old object deleted (``DeleteObjects``). The
   history keeps one redacted version per change.

Idempotent: a repeat finds the redacted versions written and the old ones gone (or deletes what is left). A version
left (step 4) or a failure (S3, DynamoDB) waits and asks again (``tries`` + 1, at most ``MAX_TRIES``), never keeping a
pattern-only result, then raises: the worker's ``Errors`` and its failure record (lib/stacks/retention-invoke.ts) show
it. Load, per try: one ``ListObjectVersions`` page per 1,000 versions of one item's folder, one ``GetObject`` per
current version file, one ``GetItem`` of the source profiles, per owed version one ``DetectPiiEntities`` per text
(one per metadata string) in a language Comprehend reads and, for an opted-in source, one model call per other
language; one ``PutItem``, and per changed version one ``PutObject`` and one ``DeleteObjects``. Comprehend and the
model are pay per use. IAM (lib/stacks/retention-worker.ts, retention-silver-pii.ts): the Silver reads
(``ReadSilverHistory``), the put on the Silver prefixes (``RedactSilverVersions``), Comprehend and the model in the
listings policy, the version listing and deletes the worker held already.
"""
from __future__ import annotations

import os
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
from shared.model_config import surface_default
from shared.pii_check import PII_CHECK_FIELD, PII_CHECK_PENDING
from shared.pii_llm import ModelCall, enrichment_model_call
from shared.pii_recheck import rechecked_fields
from shared.pii_redaction import EntityModelFailed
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
from shared.source_profiles import load_source_settings, profile_for
from shared.timestamps import now_iso
from shared.ws_repo import WorkspaceScope

__all__ = ['MODE', 'MODEL_SURFACE', 'SilverPassOwed', 'SilverRedactionFailed', 'handle', 'silver_model_call']

#: The record's store and action (never content), and its actor: no person, the deployment's own rule.
STORE: Final = 'silver'
ACTION: Final = 'pii_silver_rewrite'
ACTOR: Final = {'sub': 'voc-retention', 'kind': 'system'}
BACKOFF_SECONDS: Final = 2
MAX_BACKOFF_SECONDS: Final = 60
_ALREADY_THERE: Final = ('PreconditionFailed', '412')
#: The opt-in model pass's surface: its built-in model, pinned (LOCKSTEP lib/stacks/retention-silver-pii.ts
#: ``SILVER_PII_MODEL_IDS``, its first; pinned by lib/stacks/retention-silver-pii.test.ts).
MODEL_SURFACE: Final = 'enrichment'
#: Comprehend's name and address pass is on only with this (shared/pii_redaction.py); without it a strict pass would
#: be the patterns' alone, so no version is rewritten.
ENTITY_PASS_ENV: Final = 'PII_COMPREHEND'
_DEFAULT_PRIMARY_LANGUAGE: Final = 'en'

#: One owed version's rewrite: its key, its new body and the fields its own pass changed.
Rewrite = tuple[str, str, tuple[str, ...]]


class SilverRedactionFailed(RuntimeError):
    """S3 refused to delete an old version after its redacted one was written: the try fails (a retry finishes)."""


class SilverPassOwed(RuntimeError):
    """An owed version's strict pass could not run this try (Comprehend or the model failed, the entity pass is off,
    the source profiles are unreadable): the version stays as it was, and the next try reads it again."""


def silver_model_call(prompt: str, system: str) -> str:
    """The opt-in pass's ``ModelCall`` (shared/pii_llm.py): the enrichment surface's built-in model, pinned, on that
    surface's walk (the module docstring, step 4)."""
    return enrichment_model_call(prompt, system, model_id=surface_default(MODEL_SURFACE))


def _redacted_stamp(body: Mapping[str, Any]) -> Mapping[str, Any] | None:
    redacted = body.get('redacted')
    stamp = redacted.get('stamp') if isinstance(redacted, Mapping) else None
    return stamp if isinstance(stamp, Mapping) else None


def _recheck_stamp(bodies: Mapping[str, Mapping[str, Any]], request: SilverRewrite) -> dict[str, Any] | None:
    """The stamp of the recheck's own version (the module docstring, step 2), or None when no version is it."""
    for body in bodies.values():
        stamp = _redacted_stamp(body)
        if stamp is not None and stamp.get('updated_at') == request.stamp_at \
                and stamp.get('change_reason') == REASON_PII_CHECK:
            return dict(stamp)
    return None


def _window(request: SilverRewrite) -> tuple[str | None, str | None]:
    """The window's bounds in a version key's time format: ``(since or None, until)``."""
    return (as_key_time(request.since) if request.since is not None else None), as_key_time(request.until)


def _owed(key: str, body: Mapping[str, Any], window: tuple[str | None, str | None]) -> bool:
    """Whether the version at ``key`` is owed the strict pass (the module docstring, step 3)."""
    kept_at, (since, until) = key_time(key), window
    item = body.get('item')
    return (kept_at is not None and until is not None and (since is None or since <= kept_at) and kept_at <= until
            and 'redacted' not in body and isinstance(item, Mapping)
            and item.get(PII_CHECK_FIELD) == PII_CHECK_PENDING)


def _model_for(aggregates: Any, request: SilverRewrite, scope: WorkspaceScope | None) -> ModelCall | None:
    """The model pass for the item's source in ``scope`` when its profile opted in (``pii_llm``), else None. Read
    strongly each try; a DynamoDB error raises as itself and a corrupt row as ``SilverPassOwed``: never a pass skipped
    by default."""
    try:
        settings = load_source_settings(aggregates, scope)
    except ValueError as error:
        raise SilverPassOwed('the source profiles could not be read') from error
    profile = profile_for(settings.profiles, request.source_platform, default_pii=settings.default_pii,
                          workspace=scope is not None)
    return silver_model_call if profile.get('pii_llm') is True else None


def _plan(owed: Mapping[str, Mapping[str, Any]], stamp: Mapping[str, Any], primary_language: str,
          model_call: ModelCall | None) -> tuple[list[Rewrite], int]:
    """``(rewrites, versions left)``: each owed version's own strict pass (step 4); one that fails is left."""
    rewrites: list[Rewrite] = []
    left = 0
    for key, body in owed.items():
        item = body.get('item')
        if not isinstance(item, Mapping):
            continue
        try:
            changed = rechecked_fields(item, primary_language, model_call)
        except EntityModelFailed:
            left += 1
            continue
        rewritten = redacted_version_body(body, SilverRedaction(changed, stamp)) if changed else None
        if rewritten is not None:
            rewrites.append((key, rewritten, tuple(sorted(changed))))
    return rewrites, left


def _record(aggregates: Any, request: SilverRewrite, scope: WorkspaceScope | None, rewrites: list[Rewrite],
            left: int) -> None:
    """The try's record, first (D5): the fields its passes changed and how many versions, never content; a repeat of
    the same try finds it."""
    key = tombstone_key(request.source_platform,
                        f'{request.feedback_id}#pii_silver#{request.stamp_at}#{request.tries}', scope)
    fields = sorted({name for _key, _body, names in rewrites for name in names})
    row = {**key, 'feedback_id': request.feedback_id, 'source': request.source_platform, 'store': STORE,
           'mode': MODE, 'action': ACTION, 'reason': REASON_PII_CHECK, 'actor': ACTOR, 'fields': fields,
           'recheck_fields': list(request.fields), 'window_from': request.since or '', 'window_to': request.until,
           'stamp_at': request.stamp_at, 'try': request.tries, 'versions': len(rewrites), 'versions_left': left,
           'rewritten_at': now_iso(), **({'workspace_id': scope.ws} if scope else {})}
    try:
        aggregates.put_item(Item=row, ConditionExpression=Attr('pk').not_exists())
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise


def _rewrite(s3: Any, bucket: str, prefix: str, key: str, versions: list[str], body: str) -> None:
    """The redacted version written beside the old one, then every version of the old one deleted (step 6)."""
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


def _run(request: SilverRewrite, scope: WorkspaceScope | None, s3: Any, bucket: str, aggregates: Any,
         primary_language: str) -> dict:
    prefix = silver_item_prefix({'source_platform': request.source_platform, 'feedback_id': request.feedback_id},
                                scope)
    if prefix is None or not bucket:
        return {'status': 'ignored'}
    listed = versions_by_key(s3, bucket, prefix)
    bodies = {key: body for key in sorted(listed) if key_time(key) is not None
              for body in [kept_body(s3, bucket, key)] if body is not None}
    stamp = _recheck_stamp(bodies, request)
    if stamp is None:
        logger.info('No recheck version: nothing redacted', extra={'feedback_id': request.feedback_id})
        return {'status': 'gone', 'versions_rewritten': 0}
    window = _window(request)
    owed = {key: body for key, body in bodies.items() if _owed(key, body, window)}
    if not owed:
        return {'status': 'nothing_owed', 'versions_rewritten': 0}
    if os.environ.get(ENTITY_PASS_ENV) != '1':
        raise SilverPassOwed('the entity pass is off: no version is rewritten from the patterns alone')
    rewrites, left = _plan(owed, stamp, primary_language, _model_for(aggregates, request, scope))
    if rewrites:
        _record(aggregates, request, scope, rewrites, left)
        for key, body, _fields in rewrites:
            _rewrite(s3, bucket, prefix, key, listed[key], body)
        logger.info('Silver versions kept while a name and address check was owed are redacted, each from its own '
                    'text', extra={'feedback_id': request.feedback_id, 'versions': len(rewrites), 'left': left})
    if left:
        raise SilverPassOwed(f'{left} owed Silver version(s) could not be checked this try')
    return {'status': 'rewritten' if rewrites else 'clean', 'versions_rewritten': len(rewrites)}


def handle(event: Mapping[str, Any], s3: Any, bucket: str, aggregates: Any,
           reinvoke: Callable[[dict[str, Any]], Any], sleep: Callable[[float], Any] = time.sleep,
           primary_language: str | None = None) -> dict[str, Any]:
    """One try of one request (the module docstring); a malformed one is ignored, logged (only our code sends one).
    ``primary_language``: the enrichment's texts' language (the deployment's, ``PRIMARY_LANGUAGE``, by default)."""
    try:
        request, scope = parse_rewrite(event)
    except ValueError as error:
        logger.error('A Silver rewrite request is malformed', extra={'error': str(error)[:200]})
        return {'status': 'ignored'}
    language = primary_language or os.environ.get('PRIMARY_LANGUAGE') or _DEFAULT_PRIMARY_LANGUAGE
    try:
        return _run(request, scope, s3, bucket, aggregates, language)
    except (ClientError, BotoCoreError, SilverRedactionFailed, SilverPassOwed) as error:
        tries = request.tries + 1
        logger.warning('A Silver rewrite try failed', extra={'error_type': type(error).__name__, 'tries': tries,
                                                             'feedback_id': request.feedback_id})
        if tries >= MAX_TRIES:
            raise
        sleep(min(BACKOFF_SECONDS * 2 ** request.tries, MAX_BACKOFF_SECONDS))
        reinvoke(rewrite_event(replace(request, tries=tries), scope))
        return {'status': 'continued'}
