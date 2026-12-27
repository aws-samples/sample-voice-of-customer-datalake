"""A stored item's owed name and address check, run again (8.00.00, G121; shared/pii_check.py).

The processor runs one ``pii_recheck`` message (processor/handler.py ``_pii_recheck``) through ``run_recheck``:

1. the item is read strongly at the key the processor derived; an item gone (erased) or no longer marked
   ``pii_check: pending`` ends the check (``gone`` / ``clear``);
2. every text the item stores that the source policy redacts (shared/source_policy.py: the customer's text, its
   title, every string of its metadata, and the enrichment's text derived from it: the translation, the summary, the
   hypothesis, the quote and the persona's name) goes through the redaction again, strictly: the patterns find
   nothing new in their own placeholders, and the entity model reads what it owed (the customer's own words in the
   item's ``original_language``, the enrichment's in the deployment's primary language), and, for a source that opted
   in (``pii_llm``, shared/pii_llm.py), the enrichment model reads the texts in a language Comprehend does not;
3. the model failing again is the next try (``requeue``, ``attempt`` + 1; ``retry``), until ``MAX_RECHECK_ATTEMPTS``
   (``expired``, counted ``PiiCheckExpired``: the item keeps its mark);
4. the model passing goes through the in-place update path (TENETS.md D1, D4): the item's Silver version kept
   FIRST (``keep_version``: a version that cannot be kept raises, nothing changes and SQS retries the message), then
   ONE conditional update: the changed texts, the change stamp (``updated_by`` system, ``updated_at``,
   ``change_reason`` ``pii_check``) and the mark removed, on the condition that the item is still marked and unchanged
   since it was read (``passed``). A change that landed meanwhile is a refused condition: the next try reads it again
   (``retry``).

The kept version is redacted too (the owner's decision, 8.00.00; tenet 6 over D1): when the check redacts more, the
version holds the stricter texts in the fields the update changes (``SilverRedaction``), so the name or address the
model found is kept nowhere, and it records that the change happened: its ``reason`` ``pii_check``, its
``changed_fields``, and under ``redacted`` those fields and the update's own stamp (shared/silver_provenance.py).
Every other field is the item as it was, its mark included. A check that finds nothing new keeps a true copy. Only
``voc-retention`` deletes a version (with the item, or an erasure that matches it).

The versions OTHER changes kept while the item was marked (a category edit, a reprocess, a source update) are
redacted too (the owner's decision of 2026-12-27): a check that redacts more asks voc-retention, after its own version
and before its update (``RecheckDeps.request_rewrite``, shared/pii_silver_rewrite.py), to check the versions kept
from the item's ``pii_pending_since`` on, each strictly on its own text through ``rechecked_fields`` (every field, not
only those this check changed; lambda/jobs/retention/silver_redaction.py); the update removes the mark and its start
together. A check that changes nothing asks nothing.
"""
from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from typing import Any, Final, Literal

from boto3.dynamodb.conditions import Attr, ConditionBase
from botocore.exceptions import ClientError

from shared.aws import is_conditional_check_failure
from shared.feedback_field_edits import MAX_DERIVED_TEXT, MAX_PERSONA_NAME
from shared.ingest_schemas import MAX_METADATA_VALUE_LENGTH, MAX_TEXT_LENGTH
from shared.logging import logger, metrics
from shared.pii_check import (
    MAX_RECHECK_ATTEMPTS,
    PII_CHECK_FIELD,
    PII_CHECK_PENDING,
    PII_PENDING_SINCE_FIELD,
    RECHECK_DELAY_SECONDS,
    Recheck,
    is_pending,
    recheck_message,
)
from shared.pii_llm import ModelCall, model_entities, needs_model, redact_entities, texts_of
from shared.pii_redaction import EntityModelFailed, redact_text
from shared.pii_silver_rewrite import SilverRewrite, rewrite_request
from shared.silver_provenance import (
    REASON_PII_CHECK,
    SYSTEM_ACTOR,
    SilverRedaction,
    change_stamp,
    fields_of_update,
)
from shared.source_profiles import PII_SUMMARY_ONLY
from shared.timestamps import now_iso
from shared.ws_repo import WorkspaceScope

__all__ = ['RECHECKED_FIELDS', 'Outcome', 'RecheckDeps', 'marked_update', 'recheck_stamp', 'recheck_update',
           'rechecked_fields', 'run_recheck', 'send_recheck']

Outcome = Literal['gone', 'clear', 'passed', 'retry', 'expired']

#: A message's title bound (shared/ingest_schemas.py ``IngestMessage.title``).
_MAX_TITLE_CHARS: Final = 500
#: The customer's own words (their language: the item's ``original_language``) and their bound.
_CUSTOMER_TEXTS: Final[dict[str, int]] = {
    'original_text': MAX_TEXT_LENGTH, 'title': _MAX_TITLE_CHARS, 'direct_customer_quote': MAX_DERIVED_TEXT,
}
#: The enrichment's text derived from them (the deployment's primary language) and their bound.
_DERIVED_TEXTS: Final[dict[str, int]] = {
    'normalized_text': MAX_TEXT_LENGTH, 'problem_summary': MAX_DERIVED_TEXT,
    'problem_root_cause_hypothesis': MAX_DERIVED_TEXT, 'persona_name': MAX_PERSONA_NAME,
}
EXPIRED_METRIC: Final = 'PiiCheckExpired'
PASSED_METRIC: Final = 'PiiCheckPassed'
#: Every field a recheck may change (LOCKSTEP shared/pii_silver_rewrite.py ``REWRITABLE_FIELDS``, pinned equal by
#: shared/test/test_pii_silver_rewrite.py).
RECHECKED_FIELDS: Final = frozenset({*_CUSTOMER_TEXTS, *_DERIVED_TEXTS, 'metadata'})


@dataclass(frozen=True)
class RecheckDeps:
    """What a check needs from its caller: the item's table (boto3 shape, ``get_item(Key=…)``, ``update_item(Key=…)``,
    already held to the item's scope), the Silver version's writer (``(item as read, update kwargs, redaction) ->
    None``, raising when it cannot keep it; ``redaction`` the stricter texts and the update's stamp, to keep in the
    version instead of the item's, or None when the check changes no text), the next try's sender and the deployment's
    primary language."""

    table: Any
    keep_version: Callable[[Mapping[str, Any], Mapping[str, Any], SilverRedaction | None], None]
    requeue: Callable[[Recheck], None]
    primary_language: str
    #: The model's name and address pass for an item whose source opted in (``pii_llm``), else None (Comprehend
    #: only): read from the item's own source profile.
    model_for: Callable[[Mapping[str, Any]], ModelCall | None] = lambda _item: None
    #: (8.00.00) The request to voc-retention to redact the Silver versions other changes kept while the item was
    #: marked (shared/pii_silver_rewrite.py), sent only when the check changes a text; raising when it cannot be sent.
    #: The processor sends it (processor/handler.py ``_pii_recheck``); a caller without one sends none.
    request_rewrite: Callable[[SilverRewrite], None] = lambda _rewrite: None


def send_recheck(sqs: Any, queue_url: str, recheck: Recheck, scope: WorkspaceScope | None) -> None:
    """Queue ``recheck`` on the processing queue, ``RECHECK_DELAY_SECONDS`` from now (a failed send raises: the
    caller's record is retried, nothing written)."""
    sqs.send_message(QueueUrl=queue_url, MessageBody=json.dumps(recheck_message(recheck, scope)),
                     DelaySeconds=RECHECK_DELAY_SECONDS)


def marked_update(kwargs: Mapping[str, Any]) -> dict[str, Any]:
    """An in-place update (boto3 shape: a newer copy from the source) that also marks the item ``pii_check:
    pending``: the copy's own texts are still owed their check, so the item says so until its recheck passes. The
    mark's start, ``pii_pending_since``, is set only when absent (an item already marked keeps its window's start)."""
    clause = '#piimark = :piimark, #piisince = if_not_exists(#piisince, :piisince)'
    expression = str(kwargs['UpdateExpression'])
    marked = (expression.replace('SET ', f'SET {clause}, ', 1) if expression.startswith('SET ')
              else f'SET {clause} {expression}')
    return {**kwargs, 'UpdateExpression': marked,
            'ExpressionAttributeNames': {**kwargs.get('ExpressionAttributeNames', {}), '#piimark': PII_CHECK_FIELD,
                                         '#piisince': PII_PENDING_SINCE_FIELD},
            'ExpressionAttributeValues': {**kwargs.get('ExpressionAttributeValues', {}),
                                          ':piimark': PII_CHECK_PENDING, ':piisince': now_iso()}}


def _redacted(value: object, language: str | None, limit: int) -> object:
    """``value`` (a string, or the strings of a map's values and a list, at any depth) redacted strictly."""
    if isinstance(value, str):
        return redact_text(value, language, strict=True).text[:limit] if value else value
    if isinstance(value, Mapping):
        return {key: _redacted(item, language, limit) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return [_redacted(item, language, limit) for item in value]
    return value


def rechecked_fields(item: Mapping[str, Any], primary_language: str,
                     model_call: ModelCall | None = None) -> dict[str, Any]:
    """The item's texts whose strict redaction differs from what it stores (only those); ``EntityModelFailed`` when
    the entity model fails again. A summary-only item's ``original_text`` is the enrichment's summary (derived).
    With ``model_call`` (its source opted in, ``pii_llm``: shared/pii_llm.py) the texts in a language Comprehend does
    not read also go through the model's pass, one call per language."""
    raw = item.get('original_language') or item.get('language')
    own = raw if isinstance(raw, str) and raw else None
    summary_only = item.get('pii_policy') == PII_SUMMARY_ONLY
    plan = [(name, limit, primary_language if summary_only and name == 'original_text' else own)
            for name, limit in _CUSTOMER_TEXTS.items()]
    plan += [(name, limit, primary_language) for name, limit in _DERIVED_TEXTS.items()]
    plan.append(('metadata', MAX_METADATA_VALUE_LENGTH, own))
    present = [(name, limit, language) for name, limit, language in plan if name in item]
    current = {name: _redacted(item[name], language, limit) for name, limit, language in present}
    if model_call is not None:
        for language in dict.fromkeys(language for _name, _limit, language in present if needs_model(language)):
            fields = [(name, limit) for name, limit, lang in present if lang == language]
            entities = model_entities([text for name, _limit in fields for text in texts_of(current[name])],
                                      language, call=model_call)
            current.update({name: redact_entities(current[name], entities, limit) for name, limit in fields})
    return {name: value for name, value in current.items() if value != item[name]}


def _unchanged_since_read(item: Mapping[str, Any]) -> ConditionBase:
    stamp = item.get('updated_at')
    return Attr('updated_at').eq(stamp) if isinstance(stamp, str) and stamp else Attr('updated_at').not_exists()


def _assignments(fields: Mapping[str, Any], prefix: str) -> tuple[list[str], dict[str, str], dict[str, Any]]:
    """``(SET clauses, names, values)`` assigning each of ``fields`` (aliases ``#{prefix}{i}`` / ``:{prefix}{i}``)."""
    sets = [f'#{prefix}{index} = :{prefix}{index}' for index in range(len(fields))]
    names = {f'#{prefix}{index}': name for index, name in enumerate(fields)}
    values = {f':{prefix}{index}': value for index, value in enumerate(fields.values())}
    return sets, names, values


def recheck_stamp() -> dict[str, Any]:
    """The change stamp of a recheck that passes: ``updated_by`` system, now, ``change_reason`` ``pii_check``."""
    return change_stamp(SYSTEM_ACTOR, REASON_PII_CHECK, now_iso())


def recheck_update(key: Mapping[str, Any], item: Mapping[str, Any], changed: Mapping[str, Any],
                   stamp: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """The one conditional ``update_item`` (boto3 shape) applying ``changed`` with the change stamp (``stamp``, else a
    new ``recheck_stamp``), the mark and its start removed; conditional on the item still marked and unchanged since
    it was read."""
    sets, names, values = _assignments(changed, 'pii')
    stamp_sets, stamp_names, stamp_values = _assignments(dict(stamp) if stamp is not None else recheck_stamp(),
                                                         'stamp')
    return {
        'Key': dict(key),
        'UpdateExpression': f"SET {', '.join([*sets, *stamp_sets])} REMOVE #piicheck, #piisince",
        'ConditionExpression': Attr(PII_CHECK_FIELD).eq(PII_CHECK_PENDING) & _unchanged_since_read(item),
        'ExpressionAttributeNames': {**names, **stamp_names, '#piicheck': PII_CHECK_FIELD,
                                     '#piisince': PII_PENDING_SINCE_FIELD},
        'ExpressionAttributeValues': {**values, **stamp_values},
    }


def _next_try(recheck: Recheck, deps: RecheckDeps) -> Outcome:
    if recheck.attempt + 1 >= MAX_RECHECK_ATTEMPTS:
        metrics.add_metric(name=EXPIRED_METRIC, unit='Count', value=1)
        logger.warning('The name and address check of a stored item stopped after its last try; the item keeps its '
                       'pii_check mark', extra={'feedback_id': recheck.feedback_id, 'attempts': recheck.attempt + 1})
        return 'expired'
    deps.requeue(replace(recheck, attempt=recheck.attempt + 1))
    return 'retry'


def run_recheck(key: Mapping[str, Any], recheck: Recheck, deps: RecheckDeps) -> Outcome:
    """One try of the owed check of the item at ``key`` (the module docstring)."""
    item = deps.table.get_item(Key=dict(key), ConsistentRead=True).get('Item')
    if not item:
        return 'gone'
    if not is_pending(item):
        return 'clear'
    try:
        changed = rechecked_fields(item, deps.primary_language, deps.model_for(item))
    except EntityModelFailed:
        return _next_try(recheck, deps)
    stamp = recheck_stamp()
    kwargs = recheck_update(key, item, changed, stamp)
    # First: no update lands without its version (TENETS.md D1); the version holds the stricter texts (tenet 6).
    deps.keep_version(item, kwargs, SilverRedaction(changed, stamp) if changed else None)
    # Then (8.00.00) the versions other changes kept while the item was marked are owed the same texts: voc-retention
    # rewrites them from the version just kept (shared/pii_silver_rewrite.py). Before the update: a send that fails
    # fails this try with nothing changed.
    rewrite = rewrite_request(item, changed, stamp, now_iso())
    if rewrite is not None:
        deps.request_rewrite(rewrite)
    try:
        deps.table.update_item(**kwargs)
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise
        logger.info('A stored item changed during its name and address check; the next try reads it again',
                    extra={'feedback_id': recheck.feedback_id})
        return _next_try(recheck, deps)
    metrics.add_metric(name=PASSED_METRIC, unit='Count', value=1)
    logger.info('A stored item passed its owed name and address check', extra={
        'feedback_id': recheck.feedback_id, 'fields': sorted(changed), 'changed_fields': fields_of_update(kwargs)})
    return 'passed'
