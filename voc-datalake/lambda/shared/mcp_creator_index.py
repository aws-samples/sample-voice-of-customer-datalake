"""The global MCP tokens' creator index, completed by the tokens API itself (8.00.00, G113; docs/mcp.md).

Every global token is minted with a keys-only pointer row (shared/mcp_global_tokens.py ``creator_index_item``:
``MCPGTOKEN`` / ``CREATOR#{sub}#TOKEN#{id}``), so "my tokens" is a key-condition Query on the caller's prefix. A token
minted before the index has no pointer until the index is complete. Before 8.00.00 an operator's script completed it
(scripts/mcp_tokens/backfill_creator_index.py, still usable by hand); since then the list route does, as a step of its
own read while the mark (``CREATOR_INDEX_MARKER_SK``) is missing: ``index_pass``.

One pass reads every ``TOKEN#`` row of the partition (the read the list route made before, to merge the old layout),
keeps the caller's own rows (so nothing they minted disappears from their list meanwhile), reads each page's
pointers (BatchGetItem, consistent) and puts a missing one create-only (``attribute_not_exists(sk)``: a pointer minted
meanwhile stays as it is), at most ``MAX_POINTERS_PER_PASS`` per pass so one request stays well inside API Gateway's
29 s. A pass that found nothing left to put writes the mark, create-only, with what it read; from then on the list
reads the index alone, and the old layout is never read again. Idempotent: a pass after another writes nothing new.

The layout is unchanged (the hard delete's MCP tokens sweep relies on it): the credential at ``MCPGTOKEN`` /
``TOKEN#{id}`` with ``created_by`` and ``workspace``, the pointer at ``CREATOR#{sub}#TOKEN#{id}``. A token row whose id
or minter cannot key a pointer (no credential this app mints) is counted on the mark (``skipped_malformed``) and
logged, never indexed: authentication reads ``TOKEN#{id}`` from the credential itself and no list can name it.

Grants: none new. The tokens API's role holds Query, BatchGetItem, GetItem and PutItem on the ``MCPGTOKEN`` partition
(lib/stacks/global-mcp.ts); the code writes only pointers and the mark there.
"""
from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Final

from boto3.dynamodb.conditions import Key

from shared import mcp_global_tokens as gt
from shared.aws import put_new
from shared.batch_get import BATCH_GET_MAX_KEYS, batch_get_all
from shared.exceptions import ServiceError
from shared.logging import logger
from shared.mcp_oauth_grants import is_grant

#: The pointers one pass may put (one request); the rest go in the next request's pass.
MAX_POINTERS_PER_PASS: Final = 200
#: The mark's key (shared/mcp_global_tokens.py ``CREATOR_INDEX_MARKER_SK``).
MARK_KEY: Final = {'pk': gt.GLOBAL_TOKEN_PK, 'sk': gt.CREATOR_INDEX_MARKER_SK}
_FRESH: Final = 'attribute_not_exists(sk)'
_READ_FAILED: Final = 'Failed to read your MCP tokens'


@dataclass
class IndexPass:
    """What one pass found: the caller's own token rows, and whether the index is complete (the mark written)."""
    rows: list[dict] = field(default_factory=list)
    token_rows: int = 0
    written: int = 0
    left: int = 0
    skipped_malformed: int = 0
    #: OAuth grants (shared/mcp_oauth_grants.py), stored beside the tokens: never a personal token's pointer.
    skipped_grants: int = 0
    complete: bool = False


def marked(table: Any) -> bool:
    """Whether the index is complete on this deployment (the mark, by this pass or the script)."""
    return isinstance(table.get_item(Key=dict(MARK_KEY), ConsistentRead=True).get('Item'), dict)


def _token_pages(table: Any) -> Iterator[list[dict]]:
    """Every ``TOKEN#`` row of the partition, a page at a time (a Query, consistent: never a Scan)."""
    kwargs: dict[str, Any] = {
        'KeyConditionExpression': Key('pk').eq(gt.GLOBAL_TOKEN_PK) & Key('sk').begins_with(gt.token_sk('')),
        'ConsistentRead': True, 'Limit': BATCH_GET_MAX_KEYS,
    }
    while True:
        response = table.query(**kwargs)
        yield [item for item in response.get('Items', []) if isinstance(item, dict)]
        last = response.get('LastEvaluatedKey')
        if not last:
            return
        kwargs['ExclusiveStartKey'] = last


def pointer_for(row: Mapping[str, Any]) -> dict[str, str] | None:
    """The pointer row a token row should have; None when its id or minter cannot key one, or for an OAuth grant
    (8.00.00 review: a grant shares the tokens' layout, ``oag_…``, and is listed, counted and revoked apart)."""
    if is_grant(row):
        return None
    token_id, subject = row.get('token_id'), row.get('created_by')
    if not gt.is_path_id(token_id) or not isinstance(subject, str):
        return None
    try:
        return gt.creator_index_item(subject, str(token_id), str(row.get('created_at') or ''))
    except ValueError:
        return None


def _present(table: Any, pointers: list[dict[str, str]]) -> set[str]:
    """The sort keys of the pointers already there (one consistent BatchGetItem per 100, failing closed)."""
    if not pointers:
        return set()
    keys = [{'pk': p['pk'], 'sk': p['sk']} for p in pointers]
    return {str(item.get('sk')) for item in batch_get_all(table, keys, failure=ServiceError(_READ_FAILED))}


def _index_page(table: Any, page: list[dict], found: IndexPass) -> None:
    """Count one page's rows and put each missing pointer, while the pass may still write."""
    pointers = []
    for row in page:
        pointer = pointer_for(row)
        if is_grant(row):
            found.skipped_grants += 1
        elif pointer is None:
            found.skipped_malformed += 1
        else:
            pointers.append(pointer)
    present = _present(table, pointers)
    for pointer in pointers:
        if pointer['sk'] in present:
            continue
        if found.written >= MAX_POINTERS_PER_PASS:
            found.left += 1
        elif put_new(table, pointer, _FRESH):
            found.written += 1


def index_pass(table: Any, subject: str, now: datetime) -> IndexPass:
    """One pass (the module docstring): ``subject``'s own token rows, the missing pointers put, and the mark when none
    is left."""
    found = IndexPass()
    for page in _token_pages(table):
        found.token_rows += len(page)
        found.rows.extend(row for row in page if row.get('created_by') == subject and not is_grant(row))
        _index_page(table, page, found)
    if found.left == 0:
        put_new(table, {**MARK_KEY, 'completed_at': now.isoformat(), 'token_rows': found.token_rows,
                        'skipped_malformed': found.skipped_malformed, 'skipped_grants': found.skipped_grants,
                        'by': 'voc-mcp-tokens-api'}, _FRESH)
        found.complete = True
        logger.info('The MCP tokens creator index is complete', extra={
            'token_rows': found.token_rows, 'pointers_written': found.written,
            'skipped_malformed': found.skipped_malformed, 'skipped_grants': found.skipped_grants})
    return found
