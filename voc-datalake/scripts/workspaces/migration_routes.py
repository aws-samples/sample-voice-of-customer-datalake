"""3h-M3-4, the routes (docs/multi-workspace.md, "The cut-over mark", step 5): after M3's mark names default as where
the deployment moved, the rows that route a request to its workspace are pointed at default, in pages, each write
conditional on the row still being the deployment's. M3's runner (migrate_cutover.py) will call each ``route_*``
under its lock and freeze, after the mark, once it lands; this module holds the routes and their record.

- **The record:** every row that now serves default (routed by this run, or already default's) is recorded with its
  keyed digest (``serving_digest``: the migration key's HMAC of the canonical form of its routing fields only, the
  ones that send a request to default and decide what it may do, never one a read rewrites, such as a token's
  ``last_used_at``, since reads go on during the hold), one record a page in default's control partition
  (``WS#{d}`` / ``MIGRATION#serving#{route}#{page}``), and a closing record (``…#end``: the pages and ``done``), put
  not done when a walk starts and done when it ends. The hold's rollback compares the serving rows against the pages
  a done closing record names, and the cleanup never deletes one while it serves. Digests only: no secret, no
  address, no key of a row is kept in it. A page holds a fixed number of rows (``page_rows``) of a partition no write
  changes under the freeze, so a rerun pages it alike.
- **A route stops by name** (``RouteStopped``, its report ``stopped`` with its ``reason``): the run's guard (the lock
  lost, the freeze gone) before each page, a row changed between the read and its conditional write, more pages
  than ``max_pages``. What a stopped page routed before it is recorded, the closing record left not done; run again,
  the route counts what it routed ``already``.

Routes:

- ``tokens``: each API token and MCP grant minted in the deployment (voc-projects ``MCPGTOKEN`` / ``TOKEN#{id}``, no
  ``workspace``: shared/mcp_global_tokens.py ``token_workspace``) gets default's id, so it acts in default from the
  next request (``token_scope``); one whose ``workspace`` is stored null (read as the deployment's) too. One minted in
  another workspace, or holding a value that names none (it fails closed, never a deployment-wide token), is left as
  it is and counted ``elsewhere``. Only the ``TOKEN#`` rows are read (the ``CREATOR#`` pointers beside them hold no
  workspace), and of them only their routing fields (``TOKEN_ROUTING_FIELDS``: never a secret's hash). A token whose
  creator is not default's member stops acting once routed, refused by default's membership check (M1 counts these:
  ``owner_not_member``); a deployment admin's stops being one that runs agents (``can_run_agents``: a workspace's
  token runs none until the runs move, 3g3-r), as default's agents are copied off.
"""
from __future__ import annotations

import sys
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parent))  # migration_copy.py, beside this module
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'lambda'))  # shared.*

import migration_copy as copier
from botocore.exceptions import ClientError

from shared.aws import is_conditional_check_failure
from shared.mcp_global_tokens import GLOBAL_TOKEN_PK, WORKSPACE_ATTRIBUTE, token_sk

ROUTE_TOKENS: Final = 'tokens'
#: voc-projects, the tokens' table (M1's family table name: the stack's, by its logical name).
TOKENS_TABLE: Final = 'voc-projects'
TOKEN_SK_PREFIX: Final = token_sk('')
#: A token's or grant's fields that route it and decide what it may do (shared/mcp_global_tokens.py,
#: mcp_oauth_grants.py ``grant_item``): what the route reads and its record digests. A request's own writes
#: (``last_used_at``, the rate counters, a grant's ``origin_jtis`` and ``chain_open_until``) are not among them.
TOKEN_ROUTING_FIELDS: Final = ('pk', 'sk', WORKSPACE_ATTRIBUTE, 'created_by', 'created_by_username', 'kind', 'scope',
                               'minted_by_admin', 'project_id', 'expires_at', 'revoked_at', 'client_id')
#: The serving record's sort key head in default's control partition, its closing record's tail, a digest's bytes.
SERVING_SK_PREFIX: Final = 'MIGRATION#serving#'
END_SK: Final = 'end'
DIGEST_BYTES: Final = 32
#: Rows a page (a fixed count, so a rerun pages the frozen partition alike), and at most this many pages unless the
#: runner says more: 10,000 rows. Revoked and expired tokens are kept for good, so M3's runner passes ``max_pages``
#: from M1's count of the partition (its rows / ``PAGE_ROWS``, plus one) rather than meet the cap under the freeze;
#: the one more also covers DynamoDB's empty last page (a ``LastEvaluatedKey`` at the limit, on the last row too).
PAGE_ROWS: Final = 100
MAX_PAGES: Final = 100
#: The reasons a route stops (besides the guard's own).
CHANGED_SINCE_READ: Final = 'token_changed'
PAGE_CAP_REACHED: Final = 'page_cap_reached'

Row = dict[str, Any]
Cursor = Mapping[str, Any] | None


class RouteStopped(Exception):
    """A route stopped by name (``reason``, a fixed code): the run's guard, a changed row, the page cap."""

    def __init__(self, reason: str) -> None:
        super().__init__(f'the route stopped: {reason}')
        self.reason = reason


@dataclass(frozen=True)
class Store:
    """What the routes read and write (``dynamodb_store`` over boto3; a test's fakes otherwise)."""

    #: One strongly consistent page of a family table's partition, of the rows whose sort key starts with a prefix,
    #: projected to the fields named: its rows and the next page's start (None: the end).
    query_page: Callable[[str, str, str, tuple[str, ...], Cursor], tuple[list[Row], Cursor]]
    #: In a family table, ``attribute`` set to ``value`` on the row at ``key`` only while the row exists and has
    #: none (absent, or stored null): False when the condition failed.
    set_if_absent: Callable[[str, dict[str, str], str, str], bool]
    #: A serving record put into voc-workspaces (the run's lock holder is its one writer: a plain put).
    put_record: Callable[[Mapping[str, Any]], None]


def _no_guard() -> None:
    return None


def serving_digest(key: bytes, row: Mapping[str, Any], fields: tuple[str, ...] = TOKEN_ROUTING_FIELDS) -> str:
    """A serving row's keyed digest: of its routing ``fields`` only (the module docstring)."""
    return copier.keyed_digest(key, copier.canonical({name: row[name] for name in fields if name in row}))


def serving_record(ws: str, route: str, page: int, serving: Iterable[Mapping[str, Any]], key: bytes) -> Row:
    """One page's record of the rows that serve default: their keyed digests, sorted, packed."""
    digests = sorted(serving_digest(key, row) for row in serving)
    return {'pk': f'WS#{ws}', 'sk': f'{SERVING_SK_PREFIX}{route}#{page:06d}', 'route': route, 'page': page,
            'count': len(digests), 'digests': b''.join(bytes.fromhex(digest) for digest in digests)}


def closing_record(ws: str, route: str, *, pages: int, done: bool) -> Row:
    """A route's closing record: the pages its last walk recorded, and whether that walk ended (``done``)."""
    return {'pk': f'WS#{ws}', 'sk': f'{SERVING_SK_PREFIX}{route}#{END_SK}', 'route': route, 'pages': pages,
            'done': done}


def unpacked_digests(record: Mapping[str, Any]) -> list[str]:
    """A serving record's digests as hex, in their stored (sorted) order (DynamoDB answers the bytes as a Binary)."""
    raw = record['digests']
    packed = bytes(getattr(raw, 'value', raw))
    return [packed[start:start + DIGEST_BYTES].hex() for start in range(0, len(packed), DIGEST_BYTES)]


def route_tokens(store: Store, ws: str, key: bytes, *, apply: bool, guard: Callable[[], None] = _no_guard,
                 max_pages: int = MAX_PAGES) -> dict[str, Any]:
    """The route ``tokens`` (the module docstring): a dry run (``apply`` False) counts what it would route and writes
    nothing; ``--apply`` routes and records each page, ``guard`` called before each."""
    counts = {'read': 0, 'routed': 0, 'already': 0, 'elsewhere': 0}
    try:
        _walk_tokens(store, ws, key, counts, apply=apply, guard=guard, max_pages=max_pages)
    except RouteStopped as stopped:
        return {'route': ROUTE_TOKENS, 'status': 'stopped', 'reason': stopped.reason, **counts}
    return {'route': ROUTE_TOKENS, 'status': 'ready', 'outcome': 'routed' if apply else 'would_route', **counts}


def _walk_tokens(store: Store, ws: str, key: bytes, counts: dict[str, int], *, apply: bool,
                 guard: Callable[[], None], max_pages: int) -> None:
    """The tokens' partition page by page, ``guard`` before each; RouteStopped past ``max_pages``, or by a page."""
    cursor: Cursor = None
    for page in range(max_pages):
        guard()
        if apply and not page:
            store.put_record(closing_record(ws, ROUTE_TOKENS, pages=0, done=False))
        rows, cursor = store.query_page(TOKENS_TABLE, GLOBAL_TOKEN_PK, TOKEN_SK_PREFIX, TOKEN_ROUTING_FIELDS, cursor)
        serving: list[Row] = []
        try:
            _route_token_page(store, ws, rows, counts, serving, apply=apply)
        finally:
            if apply:
                store.put_record(serving_record(ws, ROUTE_TOKENS, page, serving, key))
        if cursor is None:
            if apply:
                store.put_record(closing_record(ws, ROUTE_TOKENS, pages=page + 1, done=True))
            return
    raise RouteStopped(PAGE_CAP_REACHED)


def _route_token_page(store: Store, ws: str, rows: Iterable[Row], counts: dict[str, int], serving: list[Row], *,
                      apply: bool) -> None:
    """One page's tokens counted and, with ``apply``, routed; each row that serves default after it added to
    ``serving`` as it goes (so a page stopped partway records what it routed)."""
    for row in rows:
        counts['read'] += 1
        current = row.get(WORKSPACE_ATTRIBUTE)
        if current == ws:
            counts['already'] += 1
            serving.append(row)
        elif current is not None:
            counts['elsewhere'] += 1
        else:
            counts['routed'] += 1
            if apply:
                if not store.set_if_absent(TOKENS_TABLE, {'pk': str(row['pk']), 'sk': str(row['sk'])},
                                           WORKSPACE_ATTRIBUTE, ws):
                    raise RouteStopped(CHANGED_SINCE_READ)
                serving.append({**row, WORKSPACE_ATTRIBUTE: ws})


def dynamodb_store(resource: Any, tables: Mapping[str, str], workspaces_table: str, *,
                   page_rows: int = PAGE_ROWS) -> Store:
    """The routes' store over boto3: ``tables`` maps a family table's logical name (``voc-projects``) to its
    deployed name (M1's ``family_tables``); ``page_rows`` rows a page."""
    workspaces = resource.Table(workspaces_table)

    def query_page(table: str, pk: str, sk_prefix: str, fields: tuple[str, ...],
                   cursor: Cursor) -> tuple[list[Row], Cursor]:
        projected = {f'#f{index}': name for index, name in enumerate(dict.fromkeys(('pk', 'sk', *fields)))}
        request: dict[str, Any] = {
            'KeyConditionExpression': '#pk = :pk AND begins_with(#sk, :prefix)',
            'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk', **projected},
            'ExpressionAttributeValues': {':pk': pk, ':prefix': sk_prefix}, 'ConsistentRead': True,
            'ProjectionExpression': ', '.join(projected), 'Limit': page_rows}
        if cursor:
            request['ExclusiveStartKey'] = dict(cursor)
        response = resource.Table(tables[table]).query(**request)
        return list(response.get('Items', [])), response.get('LastEvaluatedKey')

    def set_if_absent(table: str, key: dict[str, str], attribute: str, value: str) -> bool:
        try:
            resource.Table(tables[table]).update_item(
                Key=key, UpdateExpression='SET #attribute = :value',
                ConditionExpression=('attribute_exists(#pk) AND (attribute_not_exists(#attribute) '
                                     'OR attribute_type(#attribute, :null))'),
                ExpressionAttributeNames={'#attribute': attribute, '#pk': 'pk'},
                ExpressionAttributeValues={':value': value, ':null': 'NULL'})
        except ClientError as error:
            if is_conditional_check_failure(error):
                return False
            raise
        return True

    return Store(query_page=query_page, set_if_absent=set_if_absent,
                 put_record=lambda record: workspaces.put_item(Item=dict(record)))
