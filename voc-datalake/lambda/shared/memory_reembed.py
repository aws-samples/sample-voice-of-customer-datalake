"""A memory whose words an erasure changed is embedded again (8.00.00, G101; TENETS.md D5; docs/memory.md "Erasure").

When an erasure takes an erased review's quotes out of a memory's ``statement`` (shared/review_copies.py
``redact_memory``), the memory's ``embedding``, made from the old words, is removed with them. Until 8.00.00 the
memory was then never recalled (retrieval ranks by the embedding) until someone edited it. Since then the same write
queues ``{kind: 'reembed', pk, sk, workspace_id?}`` on the memory-extract queue (``request``; the queue's URL in
``MEMORY_EXTRACT_QUEUE_URL``, which voc-retention and the memory extractor both carry), and the extractor
(memory/extractor/handler.py routes the kind to ``process``) embeds the redacted statement and sets the embedding,
conditioned on the statement being the one it read and the memory having no embedding (an edit meanwhile embedded
it already), so the memory is recalled again with its new words.

``request`` never fails its redaction: a queue that is not configured, or a send that fails, is logged and counted
(``MemoryReembedNotQueued``, namespace ``VoC``); the memory then stays unrecalled until it is edited, as before. A
message of another shape, or naming a memory outside its workspace, is dropped (logged).
"""
from __future__ import annotations

import json
import os
from collections.abc import Mapping
from typing import Any, Final

from aws_lambda_powertools.metrics import MetricUnit
from boto3.dynamodb.types import Binary
from botocore.exceptions import ClientError

from shared.aws import get_sqs_client, is_conditional_check_failure
from shared.embeddings import embed_text
from shared.ingest_tables import table_view
from shared.logging import logger, metrics
from shared.memory_store import MEMORY_SK_PREFIX, encode_embedding
from shared.scoped_keys import named_in
from shared.ws_repo import WORKSPACE_KEY_PREFIX, WorkspaceScope

__all__ = ['KIND_REEMBED', 'process', 'reembed_message', 'request']

KIND_REEMBED: Final = 'reembed'
QUEUE_ENV: Final = 'MEMORY_EXTRACT_QUEUE_URL'
#: A memory's sort key, and the part of its partition key that every memory partition holds (shared/memory_store.py).
_MEMORY_PREFIX: Final = MEMORY_SK_PREFIX


def reembed_message(key: Mapping[str, Any], *, workspace: WorkspaceScope | None) -> dict[str, Any]:
    """The extractor's message for one memory (its workspace's ``workspace_id`` when it has one)."""
    return named_in({'kind': KIND_REEMBED, 'pk': str(key['pk']), 'sk': str(key['sk'])}, workspace)


def request(key: Mapping[str, Any], *, workspace: WorkspaceScope | None) -> bool:
    """Queue the memory's re-embedding (the module docstring); whether it was queued. Never raises."""
    url = os.environ.get(QUEUE_ENV, '')
    if not url:
        return _not_queued('QueueNotConfigured')
    try:
        get_sqs_client().send_message(QueueUrl=url,
                                      MessageBody=json.dumps(reembed_message(key, workspace=workspace)))
    except Exception as error:  # noqa: BLE001 - never raises: the redaction that asked goes on without it
        return _not_queued(type(error).__name__)
    return True


def _not_queued(error: str) -> bool:
    logger.warning('A redacted memory\'s re-embedding was not queued', extra={'error': error})
    metrics.add_metric(name='MemoryReembedNotQueued', unit=MetricUnit.Count, value=1)
    return False


def _key_of(message: Mapping[str, Any], workspace: WorkspaceScope | None) -> dict[str, str] | None:
    """The memory key a message names, when it is a memory's of the message's scope."""
    pk, sk = message.get('pk'), message.get('sk')
    if not (isinstance(pk, str) and isinstance(sk, str) and sk.startswith(_MEMORY_PREFIX) and _MEMORY_PREFIX in pk):
        return None
    in_workspace = pk.startswith(WORKSPACE_KEY_PREFIX)
    if (workspace is None) == in_workspace or (workspace is not None and not workspace.owns(pk)):
        return None
    return {'pk': pk, 'sk': sk}


def process(message: Mapping[str, Any], memory_table: Any, *, workspace: WorkspaceScope | None) -> str:
    """The extractor's side: embed the memory's statement and set its embedding (the module docstring). Answers
    ``embedded``, ``skipped`` (gone, embedded already, or no statement) or ``dropped`` (a message it refuses)."""
    key = _key_of(message, workspace)
    if key is None:
        logger.warning('A memory re-embedding message names no memory of its scope; dropping')
        return 'dropped'
    view = table_view(workspace, memory_table)
    row = view.get_item(key, ConsistentRead=True, ProjectionExpression='#s, #e',
                        ExpressionAttributeNames={'#s': 'statement', '#e': 'embedding'}).get('Item')
    if not isinstance(row, Mapping):
        return 'skipped'
    statement = row.get('statement')
    if not isinstance(statement, str) or not statement.strip() or row.get('embedding') is not None:
        return 'skipped'
    vector = embed_text(statement)
    try:
        view.update_item(key, UpdateExpression='SET #e = :e',
                         ConditionExpression='attribute_exists(pk) AND attribute_not_exists(#e) AND #s = :s',
                         ExpressionAttributeNames={'#e': 'embedding', '#s': 'statement'},
                         ExpressionAttributeValues={':e': Binary(encode_embedding(vector)), ':s': statement})
    except ClientError as error:
        if is_conditional_check_failure(error):
            return 'skipped'
        raise
    return 'embedded'
