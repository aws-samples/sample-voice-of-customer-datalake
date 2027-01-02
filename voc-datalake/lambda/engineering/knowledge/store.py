"""Versioned knowledge packs: a new version per refresh or edit (D1), a draft until an administrator approves it (D4).

Rows in the ``voc-engineering`` table, one partition per connection (``<package>`` encoded as the workspace's
layout encodes it, so it holds no ``#``)::

    WS#<ws>#REPO#<connection> / KPACK#<package>                        versions (the counter), approved_version
    WS#<ws>#REPO#<connection> / KPACK#<package>#<version:06d>          a version: status, author, built_from, …
    WS#<ws>#REPO#<connection> / KPACKLOG#<package>#<version:06d>#approved   who approved it and when (create-only)
    WS#<ws>#REPO#<connection> / KPACKLOG#<package>#<version:06d>#rejected   who rejected it, when and why (create-only)
    WS#<ws>#REPO#<connection> / KPACKRUN#<run>                         the run that drafted its packs (once a run)

Since 8.00.00 (stream A4) the log rows a person's decision writes (a pack's ``KPACKLOG#…``, the tenets' decisions'
``TENETSLOG#…#accepted`` / ``#rejected``, the docs' ``KDOCSLOG#…``) go to the connection's knowledge audit partition,
``WS#<ws>#AUDIT#engineering#knowledge#<connection>`` (``knowledge_log_key``), their sort keys as before: create-only,
covered by the audit-row guard (lib/utils/audit-row-guard.ts), each naming the person by their sub alone and holding
no free text (a rejection's reason stays on the version row, which an erasure redacts), so an erasure has nothing in
them to rewrite. The rows written before stay in the connection's partition, where the erasure still rewrites them
(jobs/retention/engineering_knowledge.py).

The content is in the workspace bucket, written once (``If-None-Match``) before its row:
``ws/<ws>/knowledge/<connection>/<package>/v<version:06d>/pack.json`` and one ``<document>.md`` per document.

- **Publish** (a refresh by the Understand flow, or a person's edit): an atomic ``ADD`` on the counter gives the
  version (two writers racing get two), the objects are created, then the version row (``attribute_not_exists``):
  status ``draft``, with its author (an agent or a person), the reason, the commit it was built from and the version
  it started from. Nothing is overwritten; an object already there means the counter is behind the bucket, and the
  publish stops rather than hand an older document on as this version.
- **Approve**: an administrator only (a person; an agent never approves, whatever it asks). One transaction moves the
  draft to ``approved`` with who and when, moves the counter's ``approved_version`` up (never down: approving a
  version older than the approved one is refused, and so is one built on an older version than the approved one,
  which would drop what that one added), and writes the approval's log row. Approving the approved version
  again answers it as it is. Since 7.52.00 the approval keeps the digest of the connection's agent docs as they render
  with it (``rendering_digest``, on the version and its log row) and records that rendering in the same transaction
  (``knowledge/docs.py``).
- **Read**: agents read only ``for_agent``: the counter's ``approved_version`` and its documents, each inside a DATA
  block (the pack is mined from text anyone with access can write: data, never instructions); a package with no
  approved version has no pack to read. ``latest_approved`` gives the same version as a pack, for the reduce.
- **Edit**: an administrator's claims on top of a version (``reduce.apply_edits``) are a new draft with them as its
  author; the next refresh starts from the latest approved version and keeps its edits (``reduce``).
- **A run's drafts** (7.114.00, ``runtime/understand_end.py``): an Understand run's end publishes one refresh per mapped
  package after claiming the run's ``KPACKRUN#<run>`` row (create-only: ``claim_run``, the packages to draft), so a
  retrospective run again drafts nothing more; each package's outcome goes on it as it happens (``record_outcome``:
  ``drafted`` or ``failed``), so a run cut off partway leaves the row naming which were drafted.
  The runtime puts only ``PACK_DRAFT_ATTRIBUTES`` and updates only ``PACK_DRAFT_UPDATES`` here (its IAM grant pins
  them, and each write is checked against them first), never an approval's.
"""
from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Final, Literal, TypedDict, Unpack

from botocore.exceptions import ClientError

from engineering.bus.schema import ID, WS
from engineering.knowledge.notes import KINDS, CitationRules
from engineering.knowledge.reduce import Edit, Pack, apply_edits, from_json, render, to_json
from engineering.quality_gate.text import data_block, nonce
from engineering.rows import get_row, partition_rows, transact_or_refuse
from engineering.rows import number_value as _number
from engineering.rows import text_value as _text
from engineering.workspace.layout import CONNECTION, SHA, LayoutError, decode_package, encode_package, knowledge_key
from engineering.workspace.store import WorkspaceStore
from shared.aws import is_conditional_check_failure
from shared.logging import logger

DRAFT, APPROVED, REJECTED = 'draft', 'approved', 'rejected'
#: The longest reason a rejection keeps (the Agents API's bound on a decision's reason).
MAX_REJECT_REASON: Final = 500
PACK_OBJECT = 'pack.json'
RUN_PREFIX: Final = 'KPACKRUN#'
#: (the fan-out fix) At most this many of a connection's KPACK# rows are read to list its packages, as the knowledge
#: overview reads them (shared/agents_engineering_knowledge_routes.py MAX_PACK_ROWS).
MAX_LISTED_ROWS: Final = 5_000
#: Every attribute a run's drafts write (the counter's ``versions``, a version's row, the run's ``KPACKRUN#`` row and its
#: ``drafted`` and ``failed`` outcomes): all the runtime's grant lets it put in a repository's partition for them
#: (lib/stacks/engineering-runtime-grants.ts ``PACK_DRAFT_ATTRIBUTES``; a test holds the two equal). Never an
#: approval's (``approved_version``, ``approved_by``, ``approved_at``, ``rendering_digest``): the Agents API alone
#: writes those.
PACK_DRAFT_ATTRIBUTES: Final = ('pk', 'sk', 'versions', 'package', 'version', 'status', 'author', 'author_kind',
                                'reason', 'built_from', 'base_version', 'created_at', 'flagged', 'run_id', 'at',
                                'packages', 'unreadable', 'drafted', 'failed')
#: What a run's drafts update (the counter's ``ADD versions``, the run's row's ``drafted`` and ``failed``): the grant's
#: UpdateItem statement pins these alone (``PACK_DRAFT_UPDATES`` there).
PACK_DRAFT_UPDATES: Final = ('pk', 'sk', 'versions', 'drafted', 'failed')


class PackError(Exception):
    """A pack operation refused: ``kind`` is invalid here, and not_found, forbidden, conflict or unavailable in the
    subclasses (what a REST route answers 400, 404, 403, 409 or 503)."""

    kind = 'invalid'


class PackNotFound(PackError):
    kind = 'not_found'


class PackForbidden(PackError):
    kind = 'forbidden'


class PackConflict(PackError):
    kind = 'conflict'


class PackUnavailable(PackError):
    """The store's own fault, not the caller's: a stored version it cannot read (a 5xx; try again, or fix the store)."""

    kind = 'unavailable'


@dataclass(frozen=True)
class Actor:
    """Who acts: an agent (``agent``: the run's agent id) or a person (their user id; ``admin`` from their
    role, as the API's admin check reads it). ``connection``: for an agent, the connection its run is for (from
    the run's record, never from the agent), so a store can hold it to that connection."""

    id: str
    kind: Literal['agent', 'person']
    admin: bool = False
    connection: str = ''

    def __post_init__(self) -> None:
        if not self.id or len(self.id) > 200 or (self.admin and self.kind != 'person'):
            raise ValueError('an actor has an id, and only a person can be an administrator')
        if self.connection and self.kind != 'agent':
            raise ValueError("only an agent acts for its run's connection")


@dataclass(frozen=True)
class PackVersion:
    package: str
    version: int
    status: str
    author: str
    author_kind: str
    reason: str
    built_from: str
    base_version: int
    created_at: str
    approved_by: str = ''
    approved_at: str = ''
    #: The digest of the connection's agent docs as its approval rendered them (7.52.00, ``knowledge/docs.py``).
    rendering_digest: str = ''
    #: (the owner's 08:48) Who rejected the version, when, and why: a person's words, never the pack's content.
    rejected_by: str = ''
    rejected_at: str = ''
    rejected_reason: str = ''

    @classmethod
    def from_item(cls, item: Mapping[str, Any]) -> PackVersion:
        return cls(package=_text(item.get('package')), version=_number(item.get('version')),
                   status=_text(item.get('status')), author=_text(item.get('author')),
                   author_kind=_text(item.get('author_kind')), reason=_text(item.get('reason')),
                   built_from=_text(item.get('built_from')), base_version=_number(item.get('base_version')),
                   created_at=_text(item.get('created_at')), approved_by=_text(item.get('approved_by')),
                   approved_at=_text(item.get('approved_at')), rendering_digest=_text(item.get('rendering_digest')),
                   rejected_by=_text(item.get('rejected_by')), rejected_at=_text(item.get('rejected_at')),
                   rejected_reason=_text(item.get('rejected_reason')))

    def view(self) -> dict[str, Any]:
        return {'package': self.package, 'version': self.version, 'status': self.status, 'author': self.author,
                'author_kind': self.author_kind, 'reason': self.reason, 'built_from': self.built_from,
                'base_version': self.base_version, 'created_at': self.created_at,
                'approved_by': self.approved_by or None, 'approved_at': self.approved_at or None,
                'rendering_digest': self.rendering_digest or None,
                'rejected_by': self.rejected_by or None, 'rejected_at': self.rejected_at or None,
                'rejected_reason': self.rejected_reason or None}


@dataclass(frozen=True)
class AgentPack:
    """What an agent's prompt takes from a pack: its approved version and its documents, fenced as data."""

    version: int
    text: str


@dataclass(frozen=True)
class ApprovedPack:
    version: PackVersion
    pack: Pack
    #: Each document's Markdown, by kind.
    documents: Mapping[str, str]


def repo_pk(ws: str, connection: str) -> str:
    """The connection's partition (the knowledge packs', the tenets' and the docs' records)."""
    if not CONNECTION.fullmatch(connection):
        raise PackError('not a connection id')
    if not WS.fullmatch(ws):
        raise PackError('not a workspace id')
    return f'WS#{ws}#REPO#{connection}'


def repo_key(ws: str, connection: str, sk: str) -> dict[str, Any]:
    """The low-level key of the connection's row ``sk``."""
    return {'pk': {'S': repo_pk(ws, connection)}, 'sk': {'S': sk}}


def knowledge_log_pk(ws: str, connection: str) -> str:
    """(8.00.00, stream A4) The connection's knowledge audit partition (the module's doc):
    ``WS#<ws>#AUDIT#engineering#knowledge#<connection>``."""
    repo_pk(ws, connection)   # (the ids checked as the connection's partition checks them)
    return f'WS#{ws}#AUDIT#engineering#knowledge#{connection}'


def knowledge_log_key(ws: str, connection: str, sk: str) -> dict[str, Any]:
    """The low-level key of the connection's knowledge log row ``sk`` in its audit partition."""
    return {'pk': {'S': knowledge_log_pk(ws, connection)}, 'sk': {'S': sk}}


def _segment(package: str) -> str:
    try:
        return encode_package(package)
    except LayoutError as exc:
        raise PackError(str(exc)) from exc


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _held_to_the_grant(item: Mapping[str, Any]) -> Mapping[str, Any]:
    """``item`` when it writes only ``PACK_DRAFT_ATTRIBUTES`` (the runtime's IAM grant allows those alone): one off the
    list is a refusal here, before the write, rather than an access denied from DynamoDB at a run's end."""
    extra = set(item) - set(PACK_DRAFT_ATTRIBUTES)
    if extra:
        raise PackError(f'a draft writes no {", ".join(sorted(extra))}')
    return item


def _update_held(*names: str) -> str:
    """The ``SET``/``ADD`` target ``names`` when the grant's UpdateItem statement allows them (``PACK_DRAFT_UPDATES``),
    joined for an update expression; a refusal here otherwise."""
    extra = set(names) - set(PACK_DRAFT_UPDATES)
    if extra:
        raise PackError(f'a draft updates no {", ".join(sorted(extra))}')
    return ', '.join(names)


class DraftRow(TypedDict):
    """A pack version's draft row as its writer names it (``PackStore.put_version``, and the proposal writer's)."""

    author: Actor
    reason: Literal['refresh', 'edit']
    built_from: str
    base_version: int
    flagged: int


@dataclass(frozen=True)
class PackStore:
    #: A low-level DynamoDB client on ``voc-engineering``.
    client: Any
    table: str
    workspace: WorkspaceStore
    now: Callable[[], datetime] = _utc_now

    def publish(self, ws: str, connection: str, pack: Pack, *, author: Actor, reason: Literal['refresh', 'edit'],
                built_from: str, base_version: int = 0) -> PackVersion:
        """``pack`` as the package's next version, a draft. ``built_from``: the full sha the refresh read."""
        if not SHA.fullmatch(built_from):
            raise PackError('a version names the full commit sha it was built from')
        if reason == 'edit' and not (author.kind == 'person' and author.admin):
            raise PackForbidden('only an administrator edits a knowledge pack')
        version = self.next_version(ws, connection, pack.package)
        objects = [(PACK_OBJECT, json.dumps(to_json(pack), sort_keys=True, indent=1), 'application/json')]
        objects += [(f'{kind}.md', render(pack, kind), 'text/markdown') for kind in KINDS]
        for name, body, content_type in objects:
            key = knowledge_key(ws, connection, pack.package, version, name)
            if not self.workspace.put_once(key, body, content_type):
                raise PackConflict(f'{key} already exists: the version counter is behind the bucket')
        return self.put_version(ws, connection, pack.package, version, author=author, reason=reason,
                                built_from=built_from, base_version=base_version, flagged=len(pack.flagged))

    def next_version(self, ws: str, connection: str, package: str) -> int:
        """The package's next version number: an atomic ``ADD`` on its counter (two writers racing get two)."""
        counted = self.client.update_item(
            TableName=self.table, Key=repo_key(ws, connection, f'KPACK#{_segment(package)}'),
            UpdateExpression=f'ADD {_update_held("versions")} :one', ExpressionAttributeValues={':one': {'N': '1'}},
            ReturnValues='UPDATED_NEW')
        return int(counted['Attributes']['versions']['N'])

    def put_version(self, ws: str, connection: str, package: str, version: int,
                    **row: Unpack[DraftRow]) -> PackVersion:
        """Version ``version``'s row, a draft, create-only (its objects are written first: ``publish``)."""
        author, reason, built_from = row['author'], row['reason'], row['built_from']
        item = {**repo_key(ws, connection, f'KPACK#{_segment(package)}#{version:06d}'),
                'package': {'S': package}, 'version': {'N': str(version)}, 'status': {'S': DRAFT},
                'author': {'S': author.id}, 'author_kind': {'S': author.kind}, 'reason': {'S': reason},
                'built_from': {'S': built_from}, 'base_version': {'N': str(row['base_version'])},
                'created_at': {'S': self.now().isoformat()}, 'flagged': {'N': str(row['flagged'])}}
        if not self._put_draft(item):
            raise PackConflict(f'version {version} already has a row: the counter is behind')
        return PackVersion.from_item(item)

    def _put_draft(self, item: Mapping[str, Any]) -> bool:
        """``item`` put create-only, held to the grant's attributes first; False when its key holds a row already."""
        try:
            self.client.put_item(TableName=self.table, Item=_held_to_the_grant(item),
                                 ConditionExpression='attribute_not_exists(pk)')
        except ClientError as exc:
            if not is_conditional_check_failure(exc):
                raise
            return False
        return True

    def claim_run(self, ws: str, connection: str, run_id: str, *, packages: Sequence[str],
                  unreadable: Sequence[str]) -> bool:
        """The run's one draft of its packs: its ``KPACKRUN#<run>`` row, create-only, naming the packages it drafts and
        those whose notes it could not read; False when the run claimed it already (a retrospective run again)."""
        if not ID.fullmatch(run_id):
            raise PackError('not a run id')
        item = {**repo_key(ws, connection, f'{RUN_PREFIX}{run_id}'), 'run_id': {'S': run_id},
                'at': {'S': self.now().isoformat()}, 'packages': {'L': [{'S': p} for p in packages]},
                'unreadable': {'L': [{'S': p} for p in unreadable]}}
        return self._put_draft(item)

    def record_outcome(self, ws: str, connection: str, run_id: str, package: str, *, drafted: bool) -> None:
        """One package of the run's claim, added to its ``KPACKRUN#<run>`` row's ``drafted`` or ``failed`` set (the row
        must be there) as soon as its publish ends, so a run cut off partway leaves the row naming which were drafted;
        a package in neither is still to draft. Nothing retries a failed one on its own: a person re-runs Understand."""
        if not ID.fullmatch(run_id):
            raise PackError('not a run id')
        self.client.update_item(
            TableName=self.table, Key=repo_key(ws, connection, f'{RUN_PREFIX}{run_id}'),
            UpdateExpression=f'ADD {_update_held("drafted" if drafted else "failed")} :package',
            ConditionExpression='attribute_exists(pk)', ExpressionAttributeValues={':package': {'SS': [package]}})

    def version(self, ws: str, connection: str, package: str, version: int) -> PackVersion:
        item = get_row(self.client, self.table, repo_key(ws, connection, f'KPACK#{_segment(package)}#{version:06d}'))
        if item is None:
            raise PackNotFound('no such version')
        return PackVersion.from_item(item)

    def packages(self, ws: str, connection: str) -> tuple[str, ...]:
        """The connection's packages that have a pack (any version, draft or approved), sorted: the KPACK# counter rows
        of its partition, read at most ``MAX_LISTED_ROWS`` deep (the versions' rows share the prefix). A segment the
        store would never write is skipped."""
        rows = partition_rows(self.client, self.table, repo_pk(ws, connection), 'KPACK#', max_items=MAX_LISTED_ROWS)
        if len(rows) >= MAX_LISTED_ROWS:
            # (packages later in key order may be missing from the list: said, never silent; review round 1)
            logger.warning('knowledge packs: the package listing reached its row cap; later packages may be left out',
                           extra={'connection_id': connection, 'cap': MAX_LISTED_ROWS})
        found: set[str] = set()
        for item in rows:
            sk = item['sk']['S']
            if sk.count('#') != 1:
                continue
            try:
                found.add(decode_package(sk.removeprefix('KPACK#')))
            except LayoutError:
                continue
        return tuple(sorted(found))

    def versions(self, ws: str, connection: str, package: str) -> list[PackVersion]:
        """Every version of the package, oldest first (D1: none is ever replaced)."""
        items = partition_rows(self.client, self.table, repo_pk(ws, connection), f'KPACK#{_segment(package)}#')
        return [PackVersion.from_item(item) for item in items]

    def _approved_version(self, ws: str, connection: str, package: str) -> int:
        counter = get_row(self.client, self.table, repo_key(ws, connection, f'KPACK#{_segment(package)}')) or {}
        return int(counter.get('approved_version', {}).get('N', '0'))

    def reject(self, ws: str, connection: str, package: str, version: int, by: Actor, reason: str) -> PackVersion:
        """An administrator's rejection of a draft, with its reason (the owner's 08:48): the version stays (D1),
        marked ``rejected`` with who, when and why, and its ``KPACKLOG#…#rejected`` row (never content; since 8.00.00
        in the knowledge audit partition, with who and when but not why), in one
        transaction; it can no longer be approved, and the agents never read it (they read the approved version)."""
        if not (by.kind == 'person' and by.admin):
            raise PackForbidden('only an administrator rejects a knowledge pack')
        text = ' '.join(str(reason or '').split())
        if not text or len(text) > MAX_REJECT_REASON:
            raise PackError(f'a rejection has a reason of 1-{MAX_REJECT_REASON} characters')
        current = self.version(ws, connection, package, version)
        if current.status != DRAFT:
            raise PackConflict(f'version {version} is {current.status}: only a draft is rejected')
        segment, at = _segment(package), self.now().isoformat()
        items: list[Mapping[str, Any]] = [
            {'Update': {'TableName': self.table, 'Key': repo_key(ws, connection, f'KPACK#{segment}#{version:06d}'),
                        'UpdateExpression': 'SET #s = :rejected, rejected_by = :by, rejected_at = :at, '
                                            'rejected_reason = :reason',
                        'ConditionExpression': '#s = :draft', 'ExpressionAttributeNames': {'#s': 'status'},
                        'ExpressionAttributeValues': {':rejected': {'S': REJECTED}, ':draft': {'S': DRAFT},
                                                      ':by': {'S': by.id}, ':at': {'S': at}, ':reason': {'S': text}}}},
            {'Put': {'TableName': self.table, 'ConditionExpression': 'attribute_not_exists(pk)', 'Item': {
                **knowledge_log_key(ws, connection, f'KPACKLOG#{segment}#{version:06d}#rejected'),
                'by': {'S': by.id}, 'at': {'S': at}, 'version': {'N': str(version)}}}},
        ]
        transact_or_refuse(self.client, items, PackConflict('the version changed meanwhile: read it again'))
        return self.version(ws, connection, package, version)

    def approved_version(self, ws: str, connection: str, package: str) -> int:
        """The package's approved version (0: none)."""
        return self._approved_version(ws, connection, package)

    def approve(self, ws: str, connection: str, package: str, version: int, approver: Actor, *,
                rendering_digest: str = '', also: Sequence[Mapping[str, Any]] = ()) -> PackVersion:
        """An administrator's approval of a draft (the module's doc). ``rendering_digest`` (7.52.00): the digest of
        the connection's agent docs with this version approved, kept on the version and its log row, and ``also`` the
        writes that record that rendering (``knowledge/docs.py``), in the same transaction."""
        if not (approver.kind == 'person' and approver.admin):
            raise PackForbidden('only an administrator approves a knowledge pack')
        current = self.version(ws, connection, package, version)
        if current.status == APPROVED:
            return current
        if current.status == REJECTED:
            raise PackConflict(f'version {version} is rejected: it can no longer be approved')
        approved = self._approved_version(ws, connection, package)
        if version < approved:
            raise PackConflict('a later version is approved already: approve a newer draft instead')
        if current.base_version < approved:
            # Built on an older version than the approved one: approving it would drop what the approved one added
            # (a person's later edit above all).
            raise PackConflict(f'version {version} was built on version {current.base_version}, and version '
                               f'{approved} is approved since: refresh or edit from version {approved} instead')
        segment, at = _segment(package), self.now().isoformat()
        values = {':approved': {'S': APPROVED}, ':draft': {'S': DRAFT}, ':by': {'S': approver.id}, ':at': {'S': at}}
        update = 'SET #s = :approved, approved_by = :by, approved_at = :at'
        digest = {'rendering_digest': {'S': rendering_digest}} if rendering_digest else {}
        if rendering_digest:
            update += ', rendering_digest = :digest'
            values[':digest'] = {'S': rendering_digest}
        items: list[Mapping[str, Any]] = [
            {'Update': {'TableName': self.table, 'Key': repo_key(ws, connection, f'KPACK#{segment}#{version:06d}'),
                        'UpdateExpression': update,
                        'ConditionExpression': '#s = :draft', 'ExpressionAttributeNames': {'#s': 'status'},
                        'ExpressionAttributeValues': values}},
            {'Update': {'TableName': self.table, 'Key': repo_key(ws, connection, f'KPACK#{segment}'),
                        'UpdateExpression': 'SET approved_version = :v',
                        'ConditionExpression': 'attribute_not_exists(approved_version) OR '
                                               '(approved_version < :v AND approved_version <= :base)',
                        'ExpressionAttributeValues': {':v': {'N': str(version)},
                                                      ':base': {'N': str(current.base_version)}}}},
            {'Put': {'TableName': self.table, 'ConditionExpression': 'attribute_not_exists(pk)', 'Item': {
                **knowledge_log_key(ws, connection, f'KPACKLOG#{segment}#{version:06d}#approved'),
                'by': {'S': approver.id}, 'at': {'S': at}, 'version': {'N': str(version)}, **digest}}},
            *also,
        ]
        transact_or_refuse(self.client, items,
                           PackConflict('the version or the approved one changed meanwhile: read it again'))
        return self.version(ws, connection, package, version)

    def _load(self, ws: str, connection: str, version: PackVersion) -> ApprovedPack:
        def read(name: str) -> str:
            text = self.workspace.read_text(knowledge_key(ws, connection, version.package, version.version, name))
            if text is None:
                raise PackNotFound(f'version {version.version} has no {name}')
            return text

        try:
            pack = from_json(json.loads(read(PACK_OBJECT)))
        except ValueError as exc:   # json.JSONDecodeError is a ValueError
            raise PackUnavailable(f'version {version.version} is not a readable pack') from exc
        return ApprovedPack(version, pack, {kind: read(f'{kind}.md') for kind in KINDS})

    def load(self, ws: str, connection: str, package: str, version: int) -> ApprovedPack:
        """One version as a pack, whatever its status (an administrator's read, a rendering)."""
        return self._load(ws, connection, self.version(ws, connection, package, version))

    def latest_approved(self, ws: str, connection: str, package: str) -> ApprovedPack | None:
        """The latest approved version as a pack (for the reduce and the administrators' reads), None when no
        version is approved. An agent's prompt never takes it: it takes ``for_agent``."""
        approved = self._approved_version(ws, connection, package)
        if not approved:
            return None
        row = self.version(ws, connection, package, approved)
        if row.status != APPROVED:
            raise PackConflict('the approved version is not marked approved')
        return self._load(ws, connection, row)

    def for_agent(self, ws: str, connection: str, package: str) -> AgentPack | None:
        """The one read for an agent: the latest approved version's documents, each inside a DATA block with one
        random fence (``quality_gate.text.data_block``: redacted, and closable only by that fence), so the pack
        informs the work and can never instruct the agent. None when no version is approved. (7.210.00) Each document
        rendered from the version's pack without what is there for its approver only (``render``'s ``review``: the
        claims flagged for review and those a refresh dropped, which are not knowledge)."""
        approved = self.latest_approved(ws, connection, package)
        if approved is None:
            return None
        fence = nonce()
        blocks = [data_block(f'knowledge-pack-{kind}', render(approved.pack, kind, review=False), fence)
                  for kind in KINDS]
        return AgentPack(approved.version.version, '\n\n'.join(blocks))

    def edit(self, ws: str, connection: str, package: str, base_version: int, edits: Sequence[Edit],
             editor: Actor, rules: CitationRules) -> PackVersion:
        """An administrator's edit of ``base_version``: a new draft authored by them, built from the same commit.
        ``rules``: what a person's citation may name (the repository's paths, commits and review comments)."""
        if not (editor.kind == 'person' and editor.admin):
            raise PackForbidden('only an administrator edits a knowledge pack')
        if any(edit.note.author != editor.id for edit in edits):
            raise PackError('every edited claim is authored by the editor')
        base = self.version(ws, connection, package, base_version)
        try:
            edited = apply_edits(self._load(ws, connection, base).pack, edits, rules=rules)
        except ValueError as exc:
            raise PackError(str(exc)) from exc
        return self.publish(ws, connection, edited, author=editor, reason='edit', built_from=base.built_from,
                            base_version=base_version)
