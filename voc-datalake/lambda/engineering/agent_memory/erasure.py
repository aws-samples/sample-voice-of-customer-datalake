"""A person's erasure from the agents' memory (TENETS.md D5), on its own so that voc-retention can run it.

The store's ``erase_person_memories`` (store.py, an administrator's call) and voc-retention's erasure by email
(jobs/retention/agent_memory.py, since 7.84.00) both erase through this module, which imports nothing but
engineering/rows.py and shared/: the retention worker's bundle holds these three files of the engineering tree and
no other (lib/stacks/retention-worker.ts).

The rows (store.py's module docstring has the whole layout)::

    WS#<ws>#AMEM#PERSON#<user>   / ...                       the person's own partition: deleted whole
                                 / REF#<partition>           a partition whose rows name them: de-identified
    AUDIT#tombstone#agent_memory_person / <sha256 of the user id>   written first, once (a re-run keeps the first);
                                        / <sha256>#<lifted at>      a later erasure's, once an admin lifted the
                                                                    refusal (shared/agent_memory_lifts.py)
    AUDIT#delete                 / <iso>#<random>            the erasure's delete record, one per run

In order: the tombstone (who, the legal basis, when; the person only as a hash; kept when there is one already); then
the person's partition counted (its rows and its ``REF#`` rows, read for their keys and ``partition`` only); when any
row of theirs is found (none is recorded where nothing is deleted, 7.84.00), the delete record (those counts), every
row naming the person in another partition names one random ``erased-…`` id of this run instead (a confirmation row is
re-keyed: its key hashes its source), then every row of the person's own partition is deleted. Nothing else is ever
deleted.

(8.00.00, stream A4) A person's decision on a repository or role memory since (approved, forgotten, restored) is an
audit row of the scope's own (store.py ``_log_pk``: ``WS#<ws>#AUDIT#engineering#memory#…``), the person by their sub
alone, under the audit-row guard, as every audit trail: this module never reaches it. The log rows written before, in
the memory's partition, are still de-identified through the ``REF#`` rows.

(8.00.00, G74) One page a step: ``erase_person_page`` does one bounded piece (the tombstone; a page of the count, at
most ``COUNT_PAGE`` keys; one ``REF#`` row's partition's page of at most ``ROW_PAGE`` rows de-identified; or a page of
at most ``ROW_PAGE`` of the person's rows deleted) and answers where the next resumes (``Page.position``, None once the
person is erased in the scope), so a person with a large memory (about 12,500 rows a connection at the store's caps) is
erased across as many hand-overs as it takes, never one call a timeout cuts every try. The position is JSON (its keys
are DynamoDB's own, typed), carried by voc-retention's cursor between invocations and checked (``checked_position``)
before it is used. ``erase_person_rows`` (the store's call) runs the pages to the end in one go, as before. A run cut
short between its pages (a failed job) is finished by the next erasure: it counts what is left and reads the
partitions the ``REF#`` rows still name (each one de-identified before any row of the person's own is deleted, so the
``REF#`` rows outlive the partitions they name).
"""
from __future__ import annotations

import re
import secrets
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Final

from botocore.exceptions import ClientError

from engineering.rows import get_row
from engineering.rows import text_value as _text
from shared.agent_memory_lifts import TOMBSTONE_PK, next_tombstone_sk, tombstone_sks
from shared.company_context import REFERENCE_SK_PREFIX
from shared.delete_audit import AUDIT_PK
from shared.digests import sha256_hex
from shared.ids import is_key_collision
from shared.legal_basis import required_legal_basis

ERASED_KIND: Final = 'agent_memory_person'
#: The attributes of a version, log or memory row that name a person.
PERSON_ATTRS: Final = ('author', 'prov_person', 'approved_by', 'by')
#: A confirmation row's attributes (store.py ``_confirmation_item``): the only ones a re-keyed confirmation is put with
#: (the retention worker's PutItem on the memory partitions is held to them, lib/stacks/retention-worker.ts).
CONFIRMATION_ATTRIBUTES: Final = ('pk', 'sk', 'source', 'comment_url', 'at')
#: (8.00.00, G74) The keys one count page reads, and the rows one de-identify or delete page reads.
COUNT_PAGE: Final = 1000
ROW_PAGE: Final = 100
#: The phases of a position (the module docstring), in order.
COUNT: Final = 'count'
DEIDENTIFY: Final = 'deidentify'
DELETE: Final = 'delete'
_PHASES: Final = frozenset({COUNT, DEIDENTIFY, DELETE})
_REF_PREFIX: Final = REFERENCE_SK_PREFIX
#: What every memory partition's key holds (``WS#<ws>#AMEM#…``), a ``REF#`` row's ``partition`` among them.
_MEMORY: Final = '#AMEM#'
#: This run's de-identified id (``erased-`` and 16 hexadecimal digits).
_ALIAS: Final = re.compile(r'\Aerased-[0-9a-f]{16}\Z')
_BAD_POSITION: Final = 'a carried agent memory erasure position is not one'
_POSITION_KEYS: Final = {COUNT: frozenset({'phase', 'from', 'rows', 'refs'}),
                         DEIDENTIFY: frozenset({'phase', 'alias', 'refs_from', 'refs_done', 'partition', 'from'}),
                         DELETE: frozenset({'phase'})}


@dataclass(frozen=True)
class Erasure:
    """What an erasure did: the person's rows deleted, the rows elsewhere de-identified, and in how many
    partitions."""

    deleted: int
    deidentified: int
    partitions: int


@dataclass(frozen=True)
class Page:
    """What one page did (``erasure``), and where the next resumes (``position``; None: the person is erased)."""

    erasure: Erasure
    position: dict[str, Any] | None


_NOTHING: Final = Erasure(0, 0, 0)


def person_partition(ws: str, person: str) -> str:
    """A person's own partition (model.py ``Scope('person', person=…).partition``, held equal by a test)."""
    return f'WS#{ws}#AMEM#PERSON#{person}'


def erase_person_rows(client: Any, table: str, ws: str, person: str, *, actor: Mapping[str, str], legal_basis: str,
                      now: datetime) -> Erasure:
    """Erase ``person`` from the agents' memory of scope ``ws`` in one go (``erase_person_page``'s pages to the end,
    refused to every scope's memory; the store's call): what it did, its counts added up."""
    deleted = deidentified = partitions = 0
    position: dict[str, Any] | None = None
    while True:
        page = erase_person_page(client, table, ws, person, actor=actor, legal_basis=legal_basis, now=now,
                                 everywhere=True, position=position)
        deleted += page.erasure.deleted
        deidentified += page.erasure.deidentified
        partitions += page.erasure.partitions
        if page.position is None:
            return Erasure(deleted, deidentified, partitions)
        position = page.position


def erase_person_page(client: Any, table: str, ws: str, person: str, *, actor: Mapping[str, str], legal_basis: str,
                      now: datetime, everywhere: bool = True, position: Mapping[str, Any] | None = None) -> Page:
    """One page of ``person``'s erasure from the agents' memory of scope ``ws`` (the module docstring), for a legal
    obligation: ``actor`` (string fields: who erases, as the tombstone and the delete record name them),
    ``legal_basis`` (checked: ValueError for an empty one or one that holds personal data). ``everywhere``: the
    tombstone refuses the person to every scope's memory (the deployment's erasure, an administrator's call), else to
    ``ws``'s alone (a workspace's own erasure, ``tombstone_sks``). ``position``: where the last page said the next
    resumes (None: the start, the tombstone). ``client``: a low-level DynamoDB client on ``table``."""
    basis = required_legal_basis(legal_basis)
    recorded = {'M': {name: {'S': str(value)} for name, value in actor.items()}}
    if position is None:
        _tombstone(client, table, ws, person, basis, recorded, now, everywhere)
        return Page(_NOTHING, {'phase': COUNT, 'from': None, 'rows': 0, 'refs': 0})
    at = checked_position(position)
    pk = person_partition(ws, person)
    if at['phase'] == COUNT:
        return _count_page(client, table, ws, person, at, basis, recorded, now)
    if at['phase'] == DEIDENTIFY:
        return _deidentify_page(client, table, pk, person, at)
    return _delete_page(client, table, pk)


def _tombstone(client: Any, table: str, ws: str, person: str, basis: str, recorded: dict[str, Any], now: datetime,
               everywhere: bool) -> None:
    """The tombstone's key in its chain (shared/agent_memory_lifts.py): the base the first time, the next one once an
    admin lifted the refusal, none while it refuses already (a re-run keeps the first)."""
    refused = next_tombstone_sk(lambda pk, sk: get_row(client, table, {'pk': {'S': pk}, 'sk': {'S': sk}}),
                                tombstone_sks(ws, person)[0 if everywhere else 1])
    if refused is None:
        return
    try:
        client.put_item(TableName=table, ConditionExpression='attribute_not_exists(pk)', Item={
            'pk': {'S': TOMBSTONE_PK}, 'sk': {'S': refused}, 'legal_basis': {'S': basis}, 'actor': recorded,
            'deleted_at': {'S': now.isoformat()}})
    except ClientError as exc:
        if not is_key_collision(exc):
            raise   # a concurrent run of the same erasure put it: the first one is kept


def _query(client: Any, table: str, pk: str, start: Mapping[str, Any] | None, limit: int, *,
           prefix: str | None = None, projection: str = '#pk, #sk') -> tuple[list[dict[str, Any]], dict | None]:
    """One consistent Query page of ``pk`` (its rows whose sort key begins with ``prefix``, when given) from
    ``start``: its items and where the next resumes (None at the end)."""
    condition = '#pk = :pk' + (' AND begins_with(#sk, :prefix)' if prefix else '')
    # Only the names the request uses: DynamoDB refuses one it does not.
    used = f'{condition} {projection}'
    names = {name: attribute for name, attribute in (('#pk', 'pk'), ('#sk', 'sk'), ('#partition', 'partition'))
             if name in used}
    request: dict[str, Any] = {
        'TableName': table, 'ConsistentRead': True, 'Limit': limit, 'KeyConditionExpression': condition,
        'ExpressionAttributeNames': names,
        'ExpressionAttributeValues': {':pk': {'S': pk}, **({':prefix': {'S': prefix}} if prefix else {})}}
    if projection:
        request['ProjectionExpression'] = projection
    if start:
        request['ExclusiveStartKey'] = dict(start)
    answer = client.query(**request)
    following = answer.get('LastEvaluatedKey')
    return list(answer.get('Items', [])), (dict(following) if following else None)


def _count_page(client: Any, table: str, ws: str, person: str, at: Mapping[str, Any], basis: str,
                recorded: dict[str, Any], now: datetime) -> Page:
    """A page of the person's partition counted, its keys only; at its end, the delete record (none where nothing of
    theirs is kept: the tombstone stands as the lasting refusal) and the de-identify phase."""
    items, following = _query(client, table, person_partition(ws, person), at['from'], COUNT_PAGE)
    rows = at['rows'] + len(items)
    refs = at['refs'] + sum(_text(item.get('sk')).startswith(_REF_PREFIX) for item in items)
    if following is not None:
        return Page(_NOTHING, {'phase': COUNT, 'from': following, 'rows': rows, 'refs': refs})
    if not rows:
        return Page(_NOTHING, None)
    stamp = now.isoformat()
    client.put_item(TableName=table, ConditionExpression='attribute_not_exists(pk)', Item={
        'pk': {'S': AUDIT_PK}, 'sk': {'S': f'{stamp}#{secrets.token_hex(16)}'}, 'kind': {'S': ERASED_KIND},
        'target': {'M': {'ws': {'S': ws}, 'person_hash': {'S': sha256_hex(person)}, 'rows': {'S': str(rows)},
                         'partitions': {'S': str(refs)}}},
        'actor': recorded, 'reason': {'S': basis}, 'deleted_at': {'S': stamp}})
    return Page(Erasure(0, 0, refs), {'phase': DEIDENTIFY, 'alias': f'erased-{secrets.token_hex(8)}',
                                      'refs_from': None, 'refs_done': False, 'partition': None, 'from': None})


def _deidentify_page(client: Any, table: str, pk: str, person: str, at: Mapping[str, Any]) -> Page:
    """The next ``REF#`` row's partition named (one key read), or a page of the partition being de-identified; the
    delete phase once every ``REF#`` row's partition is."""
    partition = at['partition']
    if partition is None:
        if at['refs_done']:
            return Page(_NOTHING, {'phase': DELETE})
        refs, following = _query(client, table, pk, at['refs_from'], 1, prefix=_REF_PREFIX,
                                 projection='#pk, #sk, #partition')
        if not refs:
            return Page(_NOTHING, {'phase': DELETE})
        named = _text(refs[0].get('partition'))
        # (a REF# row naming no memory partition names nothing to de-identify: the next one is read)
        return Page(_NOTHING, {**at, 'partition': named if _MEMORY in named else None, 'from': None,
                               'refs_from': following, 'refs_done': following is None})
    items, following = _query(client, table, partition, at['from'], ROW_PAGE, projection='')
    changed = sum(_deidentify(client, table, item, person, at['alias']) for item in items)
    if following is not None:
        return Page(Erasure(0, changed, 0), {**at, 'from': following})
    return Page(Erasure(0, changed, 0), {**at, 'partition': None, 'from': None})


def _delete_page(client: Any, table: str, pk: str) -> Page:
    """A page of the person's own rows deleted (each page reads from the partition's start: what it deleted is gone);
    None once it is empty."""
    items, following = _query(client, table, pk, None, ROW_PAGE)
    for item in items:
        client.delete_item(TableName=table, Key={'pk': item['pk'], 'sk': item['sk']})
    return Page(Erasure(len(items), 0, 0), {'phase': DELETE} if following is not None else None)


def _deidentify(client: Any, table: str, item: Mapping[str, Any], person: str, alias: str) -> int:
    """A row naming ``person`` names ``alias`` instead; a confirmation row of theirs is re-keyed (the key is a hash of
    the source). Returns 1 when the row changed, else 0."""
    if _text(item.get('source')) == f'person:{person}':
        source = f'person:{alias}'
        memory_id = _text(item.get('sk')).split('#')[1]
        kept = {name: item[name] for name in CONFIRMATION_ATTRIBUTES if name in item}
        client.put_item(TableName=table, Item={
            **kept, 'sk': {'S': f'CONF#{memory_id}#{sha256_hex(source)[:24]}'}, 'source': {'S': source}})
        client.delete_item(TableName=table, Key={'pk': item['pk'], 'sk': item['sk']})
        return 1
    named = [attr for attr in PERSON_ATTRS if _text(item.get(attr)) == person]
    if not named:
        return 0
    client.update_item(
        TableName=table, Key={'pk': item['pk'], 'sk': item['sk']},
        UpdateExpression='SET ' + ', '.join(f'#a{i} = :alias' for i in range(len(named))),
        ExpressionAttributeNames={f'#a{i}': attr for i, attr in enumerate(named)},
        ExpressionAttributeValues={':alias': {'S': alias}})
    return 1


def _checked_key(value: object) -> dict[str, Any] | None:
    """A carried DynamoDB key (``{pk: {S}, sk: {S}}``, a Query's ``LastEvaluatedKey``), or None; ValueError
    otherwise."""
    if value is None:
        return None
    if not isinstance(value, Mapping) or set(value) != {'pk', 'sk'} or not all(
            isinstance(part, Mapping) and set(part) == {'S'} and isinstance(part['S'], str)
            for part in value.values()):
        raise ValueError(_BAD_POSITION)
    return {name: {'S': str(part['S'])} for name, part in value.items()}


def _count(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(_BAD_POSITION)
    return value


def checked_position(carried: object) -> dict[str, Any]:
    """A carried position (the module docstring), checked; ValueError otherwise."""
    phase = carried.get('phase') if isinstance(carried, Mapping) else None
    if not isinstance(phase, str) or phase not in _PHASES or not isinstance(carried, Mapping) \
            or frozenset(carried) != _POSITION_KEYS[phase]:
        raise ValueError(_BAD_POSITION)
    if phase == COUNT:
        return {'phase': COUNT, 'from': _checked_key(carried['from']), 'rows': _count(carried['rows']),
                'refs': _count(carried['refs'])}
    if phase == DELETE:
        return {'phase': DELETE}
    alias, partition, done = carried['alias'], carried['partition'], carried['refs_done']
    if not isinstance(alias, str) or not _ALIAS.fullmatch(alias) or not isinstance(done, bool) or (
            partition is not None and (not isinstance(partition, str) or _MEMORY not in partition)):
        raise ValueError(_BAD_POSITION)
    return {'phase': DEIDENTIFY, 'alias': alias, 'refs_from': _checked_key(carried['refs_from']), 'refs_done': done,
            'partition': partition, 'from': _checked_key(carried['from'])}
