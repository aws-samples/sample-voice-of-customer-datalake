"""voc-projects-ttl-audit: the ``AUDIT#delete`` record of each row DynamoDB's TTL removes from voc-projects (8.00.00,
G123, TENETS.md D5; docs/deployment.md, "Projects TTL").

With ``-c enableProjectsTtl=true`` voc-projects expires the rows that carry a ``ttl`` (a review link 30 days past its
expiry and its routing row, a reviewer's daily rate row, a verification fixture's rows: lib/stacks/core-stack.ts) and
streams their keys alone (``KEYS_ONLY``) to this function, through an event filter that passes only TTL's own removals
(a ``REMOVE`` whose ``userIdentity`` is ``dynamodb.amazonaws.com`` / ``Service``; lib/stacks/projects-ttl-audit.ts).
Before 8.00.00 such a removal left no record: the delete was real (D5) but unrecorded, which is why the flag waited.
Each now writes one ``AUDIT#delete`` row in voc-projects (shared/delete_audit.py ``record_delete_once``):

- ``kind`` ``ttl_expired``, ``actor`` ``{sub: dynamodb.amazonaws.com, kind: system}``, ``reason`` ``ttl``;
- ``target``: the removed row's ``family`` (shared/project_keys.py ``TTL_ROW_FAMILIES``: ``review_link``,
  ``reviewer_rate``, ``project_row``, else ``other``), its key's SHA-256 (``key_digest``: never a link id or a
  reviewer's email digest in clear, as the row's own key holds them), and, for a workspace's row, the workspace's id
  (``workspace_id``: the record stays in the deployment's partition, as an erasure's participant record does);
- its key ``ttl_expired#{key_digest}``, put only if absent: a stream retry or a replayed range writes it once. A key
  expired again later (a verification fixture's ids repeat) keeps its first record.

A record that reaches the function but is not a TTL removal (the filter is the first check, this the second) is
skipped and counted (``TtlAuditSkipped``). A record whose write fails is its batch item's failure (Powertools' partial
response): the event source retries it, bisects a batch that keeps failing, and after its retries sends the shard range
to its failure queue, so a gap is visible and can be replayed within the stream's 24 hours. Nothing here reads or
writes anything but that one row.

Env: ``PROJECTS_TABLE``.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from aws_lambda_powertools.utilities.batch import BatchProcessor, EventType, process_partial_response
from aws_lambda_powertools.utilities.batch.types import PartialItemFailureResponse
from aws_lambda_powertools.utilities.data_classes.dynamo_db_stream_event import DynamoDBRecord
from boto3.dynamodb.types import TypeDeserializer

from shared.delete_audit import record_delete_once
from shared.digests import sha256_hex
from shared.exceptions import ConfigurationError
from shared.invocation_cost import instrumented_handler
from shared.logging import logger, metrics
from shared.project_keys import TTL_ROW_FAMILIES
from shared.tables import get_projects_table
from shared.ws_repo import is_workspace_key, scope_from_key

#: The record's kind, its actor and its reason (the module's docstring).
KIND: Final = 'ttl_expired'
TTL_PRINCIPAL: Final = 'dynamodb.amazonaws.com'
ACTOR: Final = {'sub': TTL_PRINCIPAL, 'kind': 'system'}
REASON: Final = 'ttl'
OTHER_FAMILY: Final = 'other'

processor = BatchProcessor(event_type=EventType.DynamoDBStreams)
_DESERIALIZE: Final = TypeDeserializer()


def is_ttl_removal(raw: Mapping[str, Any]) -> bool:
    """A ``REMOVE`` DynamoDB's TTL made: its ``userIdentity`` is the service's (a delete through the API has none).
    Read from the raw event, as the aggregator's ``is_ttl_expiry`` does: a missing or unreadable identity is not TTL's."""
    identity = raw.get('userIdentity')
    return (raw.get('eventName') == 'REMOVE' and isinstance(identity, Mapping)
            and identity.get('type') == 'Service' and identity.get('principalId') == TTL_PRINCIPAL)


def removed_key(raw: Mapping[str, Any]) -> tuple[str, str] | None:
    """``(pk, sk)`` of the removed row (the stream's ``Keys``, deserialized), or None when either is not text."""
    stream = raw.get('dynamodb')
    keys = stream.get('Keys') if isinstance(stream, Mapping) else None
    if not isinstance(keys, Mapping):
        return None
    try:
        pk = _DESERIALIZE.deserialize(keys['pk'])
        sk = _DESERIALIZE.deserialize(keys['sk'])
    except (KeyError, TypeError):
        return None
    return (pk, sk) if isinstance(pk, str) and isinstance(sk, str) else None


def target_of(pk: str, sk: str) -> dict[str, str]:
    """The record's ``target``: the row's family, its key's digest and, for a workspace's row, the workspace."""
    target = {'key_digest': sha256_hex(f'{pk}\n{sk}')}
    partition = pk
    if is_workspace_key(pk):
        try:
            scope = scope_from_key(pk)
        except ValueError:
            scope = None
        if scope is not None:
            target['workspace_id'] = scope.ws
            partition = pk.removeprefix(scope.prefix)
    target['family'] = next((name for prefix, name in TTL_ROW_FAMILIES if partition.startswith(prefix)), OTHER_FAMILY)
    return target


def _table() -> Any:
    table = get_projects_table()
    if table is None:
        raise ConfigurationError('PROJECTS_TABLE not configured')
    return table


def record_handler(record: DynamoDBRecord) -> dict[str, str]:
    """One stream record: its ``AUDIT#delete`` row when it is a TTL removal (the module's docstring)."""
    raw = record.raw_event
    key = removed_key(raw) if is_ttl_removal(raw) else None
    if key is None:
        metrics.add_metric(name='TtlAuditSkipped', unit='Count', value=1)
        return {'status': 'skipped'}
    target = target_of(*key)
    written = record_delete_once(_table(), kind=KIND, record_id=target['key_digest'], target=target, actor=ACTOR,
                                 reason=REASON)
    logger.info('A TTL removal recorded', extra={'family': target['family'], 'written': written})
    return {'status': 'recorded' if written else 'already'}


@instrumented_handler
def lambda_handler(event: dict, context: Any) -> PartialItemFailureResponse:
    return process_partial_response(event=event, record_handler=record_handler, processor=processor, context=context)
