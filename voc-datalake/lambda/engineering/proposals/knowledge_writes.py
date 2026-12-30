"""A run's knowledge drafts, written by voc-engineering-proposals (8.00.00, the PR #606 review, cdk-04;
docs/autonomous-engineering.md, "The learning loop").

A Tenets run's draft (runtime/tenets_end.py) and an Understand run's pack drafts (runtime/understand_end.py) are rows
of the repository's partition, ``WS#<ws>#REPO#<connection>``, beside the rows only an administrator writes: the
tenets' and each pack's counter (``TENETS``, ``KPACK#<package>``: ``versions``, and ``accepted_version`` /
``approved_version``) and the decisions' rows. IAM cannot pin a sort key, and an attribute list on a PutItem does not
stop a row being replaced: a ``PutItem {pk, sk: 'TENETS', versions}`` fits the draft's attributes and drops an
acceptance. So the runtime, which runs every model-written step, holds no write there; it asks this writer, which makes
each write with the store's own code (knowledge/tenets.py ``TenetsStore.draft``, knowledge/store.py ``PackStore``):
a counter is only ever moved (``SET versions`` on the number read, or ``ADD``), every other row is create-only.

What the writer adds, beside writer.py's scope and fence: the author is an agent of the request's connection (never a
person: a person's edits, acceptances and approvals are the Agents API's), the request names a run of this workspace
started on that connection (its own ``META``, read first), and a pack version is a refresh (an edit is a person's).

The runtime's side: ``ProposingTenetsStore`` and ``ProposingPackStore`` (proposals/knowledge_stores.py).
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import datetime
from typing import Any, Final

from engineering.knowledge.store import Actor, PackStore
from engineering.knowledge.tenets import TenetsStore
from engineering.proposals.wire import (
    PACK_CLAIM,
    PACK_COUNT,
    PACK_OUTCOME,
    PACK_VERSION,
    TENETS_DRAFT,
    ProposalRefused,
    part,
    text,
    texts,
    whole,
)
from engineering.rows import run_pk, string_attr
from engineering.workspace.store import WorkspaceStore

#: The run row's attributes a write reads first (its own run id and connection), the only ones the writer's role may
#: ask for on a run's ``META`` (lib/stacks/engineering-proposals.ts, ``ProposalRunConnection``).
RUN_META_ATTRIBUTES: Final = ('run_id', 'connection')
#: The packages one run's claim names, at most (an Understand run maps far fewer).
MAX_CLAIM_PACKAGES: Final = 500

Write = Callable[[Mapping[str, Any], Any, str, Callable[[], datetime]], dict[str, Any]]


def run_connection(client: Any, table: str, ws: str, run_id: str) -> str | None:
    """The connection the run's own row (``WS#<ws>#RUN#<run>`` / ``META``, runtime/runs.py) names, read consistently
    and projected to the two attributes IAM lets this role read there (``RUN_META_ATTRIBUTES``); None when there is no
    such run, or the row names another run (the broker's rule, connectors/records.py ``run``)."""
    item = client.get_item(TableName=table, Key={'pk': {'S': run_pk(ws, run_id)}, 'sk': {'S': 'META'}},
                           ConsistentRead=True, ProjectionExpression='#r, #c',
                           ExpressionAttributeNames={'#r': RUN_META_ATTRIBUTES[0], '#c': RUN_META_ATTRIBUTES[1]}
                           ).get('Item')
    if item is None or string_attr(item, 'run_id') != run_id:
        return None
    return string_attr(item, 'connection')


def _runs_connection(request: Mapping[str, Any], client: Any, table: str) -> tuple[str, str, str]:
    """``(ws, connection, run_id)`` of a request whose run is this workspace's and of its connection, else refused."""
    ws, connection = text(request, 'ws'), text(request, 'connection', empty=False)
    run_id = text(request, 'run_id', empty=False)
    if run_connection(client, table, ws, run_id) != connection:
        raise ProposalRefused("a knowledge draft is written by a run of that connection")
    return ws, connection, run_id


def _agent(request: Mapping[str, Any], connection: str) -> Actor:
    """The request's author: an agent acting for the request's connection (a person's writes are the Agents API's)."""
    author = part(request, 'author')
    if text(author, 'connection') != connection:
        raise ProposalRefused("a draft's author is an agent of the request's connection")
    return Actor(text(author, 'id', empty=False), 'agent', connection=connection)


def _packs(client: Any, table: str, now: Callable[[], datetime]) -> PackStore:
    # (rows only: none of these writes reads or writes a workspace object, so the store names no bucket)
    return PackStore(client, table, WorkspaceStore(None, ''), now=now)


def _tenets_draft(request: Mapping[str, Any], client: Any, table: str, now: Callable[[], datetime]) -> dict[str, Any]:
    ws, connection, run_id = _runs_connection(request, client, table)
    drafted = TenetsStore(client, table, now=now).draft(ws, connection, part(request, 'record'),
                                                        author=_agent(request, connection), run_id=run_id)
    return {'ok': True, 'version': None if drafted is None else drafted.version}


def _pack_count(request: Mapping[str, Any], client: Any, table: str, now: Callable[[], datetime]) -> dict[str, Any]:
    ws, connection, _run = _runs_connection(request, client, table)
    return {'ok': True, 'version': _packs(client, table, now).next_version(ws, connection,
                                                                           text(request, 'package', empty=False))}


def _pack_version(request: Mapping[str, Any], client: Any, table: str, now: Callable[[], datetime]) -> dict[str, Any]:
    ws, connection, _run = _runs_connection(request, client, table)
    if text(request, 'reason') != 'refresh':
        raise ProposalRefused("a run drafts a refresh: an edit is a person's")
    version = _packs(client, table, now).put_version(
        ws, connection, text(request, 'package', empty=False), whole(request, 'version'),
        author=_agent(request, connection), reason='refresh', built_from=text(request, 'built_from', empty=False),
        base_version=whole(request, 'base_version'), flagged=whole(request, 'flagged'))
    return {'ok': True, 'version': version.version}


def _pack_claim(request: Mapping[str, Any], client: Any, table: str, now: Callable[[], datetime]) -> dict[str, Any]:
    ws, connection, run_id = _runs_connection(request, client, table)
    claimed = _packs(client, table, now).claim_run(
        ws, connection, run_id, packages=texts(request, 'packages', MAX_CLAIM_PACKAGES),
        unreadable=texts(request, 'unreadable', MAX_CLAIM_PACKAGES))
    return {'ok': True, 'written': claimed}


def _pack_outcome(request: Mapping[str, Any], client: Any, table: str, now: Callable[[], datetime]) -> dict[str, Any]:
    ws, connection, run_id = _runs_connection(request, client, table)
    drafted = request.get('drafted')
    if not isinstance(drafted, bool):
        raise ProposalRefused('drafted is true or false')
    _packs(client, table, now).record_outcome(ws, connection, run_id, text(request, 'package', empty=False),
                                              drafted=drafted)
    return {'ok': True}


#: Each knowledge operation's write (writer.py ``WRITES`` takes them; its test holds the keys equal to ``wire.OPS``).
KNOWLEDGE_WRITES: Final[Mapping[str, Write]] = {
    TENETS_DRAFT: _tenets_draft, PACK_COUNT: _pack_count, PACK_VERSION: _pack_version, PACK_CLAIM: _pack_claim,
    PACK_OUTCOME: _pack_outcome,
}


# ── writing a request (the runtime's side) ──────────────────────────────────
def knowledge_request(op: str, ws: str, connection: str, run_id: str, **fields: Any) -> dict[str, Any]:
    """One knowledge operation's request: its scope, connection and run, and its own ``fields`` (an ``author`` Actor
    goes on the wire as an agent's id and connection; a person's is refused here, before anything is sent)."""
    author = fields.pop('author', None)
    if isinstance(author, Actor):
        if author.kind != 'agent':
            raise ProposalRefused("the proposal writer writes an agent's drafts only")
        fields['author'] = {'id': author.id, 'connection': author.connection}
    return {'op': op, 'ws': ws, 'connection': connection, 'run_id': run_id, **fields}
