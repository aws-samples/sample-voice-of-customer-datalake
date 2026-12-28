"""The Silver contract (TENETS.md D1, D2, D4): how an item was made, and every version it had.

Every processed feedback item (``voc-feedback``, the Silver tier) says how it was made:

- ``pipeline_version``: the app release that wrote it (env ``APP_VERSION``, the same source as
  the raw archive's ``connector-version``, ``shared/raw_versions.py``); ``'unknown'`` when unset;
- ``enrichment_mode``: ``llm`` (the model answered), ``defaults`` (the model call failed and the
  fallback values were stored), ``reprocess_*`` (a category
  reprocess job), ``source_update`` (a newer copy from the source, a CSV correction);
- ``enriched_at`` and ``llm_metadata`` ``{model_name, requested_model, prompt_version, latency_ms,
  error?}``: ``model_name`` is the model that ANSWERED (after a capacity fallback it differs from
  ``requested_model``).

An in-place change of a stored item first keeps the item AS IT WAS (``keep_silver_version``, before the change is
written; 8.00.00): a write-once JSON object in the raw bucket,
``silver/{source_platform}/{feedback_id}/{YYYYMMDDTHHMMSSffffffZ}-{sha8}.json`` (an item of a workspace:
``ws/{ws}/silver/…``, docs/multi-workspace.md), holding the item, the actor ``{sub, kind}``, the reason and the
fields of the change it was kept before. The item then carries
``updated_by`` / ``updated_at`` / ``change_reason`` (``change_stamp``). A kept version is a copy of
the Silver row, which is already policy-applied, and a summary-only item's version never holds the
fields that policy drops (``_policy_safe``), even if an older item still does. Only ``voc-retention`` deletes these objects, with the item
(``silver_item_prefix``).

A change is never written without its version (TENETS.md D1, 8.00.00): a failed put is logged (no content), counted
(``SilverVersionFailures``) and raised (``SilverVersionNotKept``), and the caller leaves the item as it was (an API
edit answers its error, the processor's message is retried by SQS, a reprocess job counts the review ``failed``).
Because the version is written first, a change that is then refused (a 409, the item gone) leaves a version too: a
true copy of a state the item held, of a change that did not land; the item's own ``updated_by`` / ``change_reason``
say which change did.

One version is not a true copy, by the owner's decision (8.00.00, tenet 6 over D1): the one a ``pii_check`` recheck
keeps before it writes stricter texts (shared/pii_recheck.py). It holds those stricter texts in the fields the recheck
changes (``SilverRedaction``), so no history keeps a name or address the check found, and it says so: its body's
``redacted`` names those fields and the change's stamp (``updated_by``, ``updated_at``, ``change_reason``), beside the
usual ``reason`` and ``changed_fields``. Its every other field is the item as it was, the mark ``pii_check: pending``
included. The versions other changes kept while the item was so marked are then checked by ``voc-retention``, each
strictly on its own text, and rewritten where that check changes a text (8.00.00, the owner's decision of 2026-12-27:
``redacted_version_body``, a new object under the same time, ``version_key``; lambda/jobs/retention/
silver_redaction.py), their old objects deleted.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Final, Literal

from botocore.exceptions import ClientError

from shared.actor_stamp import stamped_actor
from shared.archive_keys import archive_key_stem
from shared.dynamo_values import plain
from shared.feedback_partitions import partition_source
from shared.logging import logger, metrics
from shared.raw_versions import UNKNOWN_VERSION
from shared.source_profiles import PII_SUMMARY_ONLY, SUMMARY_ONLY_DROPPED_FIELDS
from shared.timestamps import parse_iso
from shared.ws_repo import WorkspaceScope, is_workspace_key, s3_key

# Also part of the contract, imported by name (the reprocess worker, tests): PIPELINE_VERSION,
# REASON_REPROCESS, EnrichmentMode, contract_llm_metadata.
__all__ = [
    'KEY_TIME_FORMAT',
    'REASON_CATEGORY_EDIT',
    'REASON_CSV_CORRECTION',
    'REASON_DATA_EXPLORER_EDIT',
    'REASON_DIMENSIONS_EDIT',
    'REASON_ENRICHMENT_RETRY',
    'REASON_PII_CHECK',
    'REASON_SOURCE_UPDATE',
    'SILVER_PREFIX',
    'SYSTEM_ACTOR',
    'SilverRedaction',
    'SilverVersionNotKept',
    'as_key_time',
    'change_stamp',
    'fields_of_update',
    'keep_silver_version',
    'key_time',
    'provenance',
    'redacted_version_body',
    'silver_item_prefix',
    'version_key',
]

PIPELINE_VERSION: Final[str] = os.environ.get('APP_VERSION') or UNKNOWN_VERSION
SILVER_PREFIX: Final = 'silver/'
#: The Silver history's folder inside a workspace: ``ws/{ws}/silver/`` (shared/ws_repo.py ``s3_key``).
SILVER_TIER: Final = 'silver'

EnrichmentMode = Literal[
    'llm', 'defaults', 'reprocess_processed', 'reprocess_raw', 'reprocess_dimensions', 'source_update',
]

REASON_CATEGORY_EDIT: Final = 'category_edit'
REASON_DIMENSIONS_EDIT: Final = 'dimensions_edit'
REASON_DATA_EXPLORER_EDIT: Final = 'data_explorer_edit'
REASON_CSV_CORRECTION: Final = 'csv_correction'
REASON_SOURCE_UPDATE: Final = 'source_update'
REASON_REPROCESS: Final = 'reprocess'
#: (8.00.00, G121) The owed name and address check of a live record, run again and passed (shared/pii_recheck.py).
REASON_PII_CHECK: Final = 'pii_check'
#: (8.00.00, G177) The re-enrich pass's enrichment of a review stored pending on a Bedrock outage.
REASON_ENRICHMENT_RETRY: Final = 'enrichment_retry'
#: Every reason a change may give: a kept version with another one is still kept, and logged.
CHANGE_REASONS: Final = frozenset({
    REASON_CATEGORY_EDIT, REASON_DIMENSIONS_EDIT, REASON_DATA_EXPLORER_EDIT, REASON_CSV_CORRECTION,
    REASON_SOURCE_UPDATE, REASON_REPROCESS, REASON_PII_CHECK, REASON_ENRICHMENT_RETRY,
})

#: The actor of a change no person made (a source update, a CSV correction the queue applies).
SYSTEM_ACTOR: Final = {'sub': 'system', 'kind': 'system'}

_LLM_METADATA_FIELDS: Final = ('model_name', 'requested_model', 'prompt_version', 'latency_ms', 'error')
_MAX_REASON_CHARS: Final = 64
_SHA_CHARS: Final = 8
_ALREADY_KEPT: Final = 'PreconditionFailed'
FAILURE_METRIC: Final = 'SilverVersionFailures'
#: The change stamp ``change_stamp`` writes: not a change of the item's content.
_STAMP_FIELDS: Final = frozenset({'updated_by', 'updated_at', 'change_reason'})
#: An attribute-name placeholder in an UpdateExpression.
_ALIAS_RE: Final = re.compile(r'#\w+')
#: A version key's time (UTC, microseconds), its first part: ``{KEY_TIME_FORMAT}-{sha8}.json``.
KEY_TIME_FORMAT: Final = '%Y%m%dT%H%M%S%fZ'
_KEY_NAME_RE: Final = re.compile(r'(\d{8}T\d{12}Z)-[0-9a-f]{8}\.json')


class SilverVersionNotKept(Exception):
    """The item's version could not be written: the caller must not change the item (TENETS.md D1)."""


@dataclass(frozen=True)
class SilverRedaction:
    """(8.00.00) What a privacy change writes, applied to the version it keeps first (the module docstring).

    ``fields``: the changed fields' stricter values, written over the item's in the version; ``stamp``: the change
    stamp the change writes (``change_stamp``), recorded in the version's ``redacted``.
    """

    fields: Mapping[str, Any]
    stamp: Mapping[str, Any]


def _now() -> datetime:
    return datetime.now(UTC)


def contract_llm_metadata(metadata: Mapping[str, Any]) -> dict[str, Any]:
    """The contract's ``llm_metadata`` fields of ``metadata`` (absent ones left out)."""
    return {name: metadata[name] for name in _LLM_METADATA_FIELDS if metadata.get(name) is not None}


def provenance(
    mode: EnrichmentMode, *, llm_metadata: Mapping[str, Any] | None = None, at: str | None = None,
) -> dict[str, Any]:
    """The provenance fields an enriched or changed item carries (``llm_metadata`` omitted when None)."""
    fields: dict[str, Any] = {
        'pipeline_version': PIPELINE_VERSION,
        'enrichment_mode': mode,
        'enriched_at': at or _now().isoformat(),
    }
    if llm_metadata is not None:
        fields['llm_metadata'] = contract_llm_metadata(llm_metadata)
    return fields


def _actor(actor: Mapping[str, str]) -> dict[str, str]:
    return stamped_actor(actor, fallback=SYSTEM_ACTOR)


def change_stamp(actor: Mapping[str, str], reason: str, at: str | None = None) -> dict[str, Any]:
    """``updated_by`` ``{sub, kind}`` (and a plan step's ``plan_id``, shared/actor_stamp.py), ``updated_at`` and
    ``change_reason`` of an in-place change."""
    return {'updated_by': _actor(actor), 'updated_at': at or _now().isoformat(), 'change_reason': reason}


def _source_of(item: Mapping[str, Any]) -> str:
    source = item.get('source_platform')
    if isinstance(source, str) and source:
        return source
    # A deployment item's partition only: a workspace item's versions were always kept under ``unknown`` without one.
    pk = item.get('pk')
    return (None if is_workspace_key(pk) else partition_source(pk)) or 'unknown'


def silver_item_prefix(item: Mapping[str, Any], scope: WorkspaceScope | None = None) -> str | None:
    """``silver/{source}/{feedback_id}/``: the folder of every kept version of ``item`` (None without an id);
    ``ws/{ws}/silver/{source}/{feedback_id}/`` for an item of the workspace ``scope`` (shared/ws_repo.py ``s3_key``)."""
    feedback_id = item.get('feedback_id')
    if not isinstance(feedback_id, str) or not feedback_id:
        return None
    source, stem = archive_key_stem(_source_of(item)), archive_key_stem(feedback_id)
    if scope is not None:
        return s3_key(scope, SILVER_TIER, source, stem) + '/'
    return f'{SILVER_PREFIX}{source}/{stem}/'


def _in_its_scope(item: Mapping[str, Any], scope: WorkspaceScope | None) -> bool:
    """Whether ``item``'s partition is ``scope``'s: a workspace item's version only under its workspace, and a
    deployment-wide item's never under one (a mismatch keeps no version rather than one in the wrong place)."""
    pk = item.get('pk')
    return not is_workspace_key(pk) if scope is None else scope.owns(pk)


def fields_of_update(update_kwargs: Mapping[str, Any]) -> list[str]:
    """The item fields an ``update_item`` call SETs or REMOVEs (its change stamp left out), sorted."""
    expression = update_kwargs.get('UpdateExpression')
    names = update_kwargs.get('ExpressionAttributeNames')
    if not isinstance(expression, str) or not isinstance(names, Mapping):
        return []
    fields = {str(names.get(alias, alias)) for alias in _ALIAS_RE.findall(expression)}
    return sorted(fields - _STAMP_FIELDS)


def _policy_safe(item: Mapping[str, Any]) -> Mapping[str, Any]:
    """``item`` without what its source's summary-only policy never stores (TENETS.md tenet 6 over D2).

    A summary-only review should already hold none of these; one that still does (customer text a reprocess
    wrote back before 6.03.00) must not be copied into write-once history, where only an erasure reaches it.
    """
    if item.get('pii_policy') != PII_SUMMARY_ONLY:
        return item
    return {key: value for key, value in item.items() if key not in SUMMARY_ONLY_DROPPED_FIELDS}


def _redacted_entry(fields: Mapping[str, Any], stamp: Mapping[str, Any]) -> dict[str, Any]:
    """A redacted version's ``redacted``: the fields holding the stricter texts and the change's stamp."""
    return {'fields': sorted(str(name) for name in fields), 'stamp': plain(dict(stamp))}


def _version_body(
    item: Mapping[str, Any], actor: Mapping[str, str], reason: str, changed_fields: Sequence[str], kept_at: str,
    redaction: SilverRedaction | None = None,
) -> str:
    kept = {**item, **redaction.fields} if redaction is not None else item
    body: dict[str, Any] = {
        'item': plain(_policy_safe(kept)),
        'actor': _actor(actor),
        'reason': reason[:_MAX_REASON_CHARS],
        'changed_fields': sorted({str(name) for name in changed_fields}),
        'kept_at': kept_at,
    }
    if redaction is not None:
        body['redacted'] = _redacted_entry(redaction.fields, redaction.stamp)
    return json.dumps(body, sort_keys=True, default=str)


def redacted_version_body(body: Mapping[str, Any], redaction: SilverRedaction) -> str | None:
    """(8.00.00, the owner's decision of 2026-12-27) A kept version's decoded ``body`` with ``redaction``'s stricter
    texts written over the fields its item holds (only those: a field it did not hold is never added), and
    ``redacted`` naming them and the change's stamp, the shape a recheck's own version has; every other part of the
    body as it was kept. None when its item holds none of the fields. voc-retention writes it for a version another
    change kept while the item was marked ``pii_check: pending`` (lambda/jobs/retention/silver_redaction.py)."""
    item = body.get('item')
    if not isinstance(item, Mapping):
        return None
    fields = {name: value for name, value in redaction.fields.items() if name in item}
    if not fields:
        return None
    rewritten = {**body, 'item': plain(_policy_safe({**item, **fields})),
                 'redacted': _redacted_entry(fields, redaction.stamp)}
    return json.dumps(rewritten, sort_keys=True, default=str)


def version_key(prefix: str, key_time: str, body: str) -> str:
    """A version's key: ``{prefix}{key_time}-{sha8 of body}.json`` (``key_time`` in ``KEY_TIME_FORMAT``)."""
    digest = hashlib.sha256(body.encode('utf-8')).hexdigest()[:_SHA_CHARS]
    return f'{prefix}{key_time}-{digest}.json'


def key_time(key: str) -> str | None:
    """The time part (``KEY_TIME_FORMAT``) of a version's key, None for a key no version of this platform has."""
    match = _KEY_NAME_RE.fullmatch(key.rsplit('/', 1)[-1])
    return match.group(1) if match else None


def as_key_time(value: str) -> str | None:
    """An ISO 8601 time in a version key's ``KEY_TIME_FORMAT`` (UTC), None when it is not one."""
    moment = parse_iso(value)
    return moment.astimezone(UTC).strftime(KEY_TIME_FORMAT) if moment is not None else None


def _is_already_kept(error: ClientError) -> bool:
    return str(error.response.get('Error', {}).get('Code', '')) == _ALREADY_KEPT


def _s3() -> Any:
    from shared.aws import get_s3_client  # lazy: only the writers need the client

    return get_s3_client()


def keep_silver_version(
    item: Mapping[str, Any], *, actor: Mapping[str, str], reason: str, changed_fields: Sequence[str],
    scope: WorkspaceScope | None = None, redaction: SilverRedaction | None = None,
) -> str:
    """Write ``item`` as it was read, write-once, BEFORE the caller's change; its ``s3://`` URI.

    With ``redaction`` (a ``pii_check`` recheck that redacts more; an empty one is ignored) the version holds the
    stricter texts in its fields and records them and the change's stamp under ``redacted`` (the module docstring).

    An item of a workspace (``scope``, its ``pk`` in it) is kept under ``ws/{ws}/silver/``. An item whose ``pk`` is
    not in ``scope`` (or a workspace item kept without one), no bucket, no feedback id, or a put that fails raises
    ``SilverVersionNotKept`` (logged and counted, ``SilverVersionFailures``): the caller then leaves the item as it
    was. A 412 (the same version already kept) is a success.
    """
    if reason not in CHANGE_REASONS:
        logger.warning('Silver version kept with an undeclared reason', extra={'reason': reason[:_MAX_REASON_CHARS]})
    if not _in_its_scope(item, scope):
        raise _not_kept(reason, 'the item is not in the scope it was kept in')
    bucket = os.environ.get('RAW_DATA_BUCKET', '')
    prefix = silver_item_prefix(item, scope)
    if not bucket or prefix is None:
        raise _not_kept(reason, 'no bucket or no feedback id')
    moment = _now()
    body = _version_body(item, actor, reason, changed_fields, moment.isoformat(),
                         redaction if redaction is not None and redaction.fields else None)
    key = version_key(prefix, moment.strftime(KEY_TIME_FORMAT), body)
    try:
        _s3().put_object(Bucket=bucket, Key=key, Body=body.encode('utf-8'),
                         ContentType='application/json', IfNoneMatch='*')
    except ClientError as exc:
        if not _is_already_kept(exc):
            raise _not_kept(reason, type(exc).__name__) from exc
    except Exception as exc:  # a client that could not be built, a connection error: the change does not run
        raise _not_kept(reason, type(exc).__name__) from exc
    return f's3://{bucket}/{key}'


def _not_kept(reason: str, why: str) -> SilverVersionNotKept:
    """The failure, logged (never the item's content) and counted, to raise."""
    logger.warning('Silver version not kept', extra={'reason': reason, 'why': why})
    metrics.add_metric(name=FAILURE_METRIC, unit='Count', value=1)
    return SilverVersionNotKept(f'the version before a {reason} could not be kept: {why}')
