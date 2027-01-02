"""An agents' memory refusal and its lift (8.00.00; TENETS.md D4, D5; docs/source-policies.md, "The engineering
agents").

An erasure of a person from the agents' memory (engineering/agent_memory/erasure.py) first writes a tombstone, which
refuses the person to the memory for good: the memory never learns them again. Its key is the person's hash, the
deployment's (``<sha256 of the user id>``, every scope's memory) or a workspace's own (``<ws>#<sha256>``, that
workspace's memory alone: ``tombstone_sks``). Audit rows never change (D4), so a refusal is lifted by a row of its own,
never by changing or removing the tombstone:

    voc-engineering  AUDIT#tombstone#agent_memory_person       / <base>            the first erasure's tombstone
                                                               / <base>#<lifted at> a later erasure's, once lifted
                     AUDIT#tombstone_lift#agent_memory_person  / <the tombstone's key> its lift: who, when, why, and
                                                                                     the tombstone's own time

Each row is put once (``attribute_not_exists``). A refusal is a chain read by key (``_walk``): the base tombstone; its
lift, if any; then the tombstone a later erasure wrote after that lift (``<base>#<lifted_at>``), its lift, and so on,
at most ``MAX_CYCLES`` tombstones (past them it reads as refused: fail closed). The person is refused while the last
tombstone of the chain has no lift. A later erasure of a lifted person writes the next tombstone of the chain
(``next_tombstone_sk``), so the refusal holds again; a re-run of an erasure finds its own tombstone and writes nothing.

An admin lifts a refusal (``lift_refusal``: the settings API's ``POST /settings/erasure/agent-memory-lift``): the
deployment's admins the deployment's tombstone, a workspace's admins that workspace's own. The reason is required
(the legal basis's rules: no personal data) and the lift is recorded first in an audit row, then put as the lift row.
Only key reads (GetItem) and create-only puts: the memory's readers keep their grants.
"""
from __future__ import annotations

import secrets
from collections.abc import Callable, Mapping
from typing import Any, Final

from botocore.exceptions import ClientError

from shared.aws import is_conditional_check_failure
from shared.digests import sha256_hex
from shared.exceptions import ConflictError, NotFoundError

__all__ = ['AUDIT_KIND', 'TOMBSTONE_PK', 'is_refused', 'lift_refusal', 'next_tombstone_sk', 'tombstone_sk',
           'tombstone_sks']

TOMBSTONE_PK: Final = 'AUDIT#tombstone#agent_memory_person'
LIFT_PK: Final = 'AUDIT#tombstone_lift#agent_memory_person'
#: The kind of a lift's audit row (the deployment's ``AUDIT#erasure_resolutions``, a workspace's ``AUDIT#WS#{ws}``).
AUDIT_KIND: Final = 'agent_memory_lift'
#: Tombstones read in one chain at most: an erasure, a lift and an erasure again this many times reads as refused.
MAX_CYCLES: Final = 20

#: A low-level item of voc-engineering by ``(pk, sk)``, or None (a consistent GetItem: engineering/rows.py ``get_row``).
GetRow = Callable[[str, str], Mapping[str, Any] | None]

_NONE: Final = 'No refusal of this person to the agents\' memory in this scope'
_LIFTED: Final = "This person's refusal to the agents' memory is lifted already"


def tombstone_sks(ws: str, person: str) -> tuple[str, str]:
    """The two tombstones that refuse ``person`` to the memory of scope ``ws``: the deployment's, everywhere
    (``<sha256 of the user id>``), and that one scope's own (``<ws>#<sha256 of the user id>``), which a workspace's
    own erasure writes, so it never reaches another workspace's memory (TENETS.md D8)."""
    return tombstone_sk(person, None), tombstone_sk(person, ws)


def tombstone_sk(person: str, ws: str | None) -> str:
    """The key of one refusal of ``person``: the deployment's (``ws`` None) or scope ``ws``'s own."""
    hashed = sha256_hex(person)
    return hashed if ws is None else f'{ws}#{hashed}'


def _text(item: Mapping[str, Any], name: str) -> str:
    value = item.get(name)
    return str(value.get('S', '')) if isinstance(value, Mapping) else ''


def _walk(get: GetRow, base: str) -> tuple[str, Mapping[str, Any] | None, bool]:
    """``(key, tombstone, refused)``: the chain's last tombstone key (or where the next one goes), its row, and
    whether it refuses (it has no lift). The module docstring has the chain."""
    key = base
    for _ in range(MAX_CYCLES):
        tombstone = get(TOMBSTONE_PK, key)
        if tombstone is None:
            return key, None, False
        lift = get(LIFT_PK, key)
        lifted_at = _text(lift, 'lifted_at') if lift is not None else ''
        if not lifted_at:
            return key, tombstone, True
        key = f'{base}#{lifted_at}'
    return key, None, True


def is_refused(get: GetRow, ws: str, person: str) -> bool:
    """Whether a tombstone refuses ``person`` to the memory of ``ws`` now: the deployment's or the scope's own."""
    return any(_walk(get, base)[2] for base in tombstone_sks(ws, person))


def next_tombstone_sk(get: GetRow, base: str) -> str | None:
    """Where an erasure's tombstone goes under ``base``: ``base`` itself the first time, the chain's next key once
    lifted, None while it refuses already (a re-run, or an erasure of a person refused: nothing is written)."""
    key, _tombstone, refused = _walk(get, base)
    return None if refused else key


def lift_refusal(client: Any, table: str, get: GetRow, base: str, *, by_sub: str, reason: str, now: str,
                 record: Callable[[dict[str, str]], None]) -> dict[str, str]:
    """Lift the refusal under ``base`` (a key of ``tombstone_sks``): ``record`` writes the audit row first (it raises
    on failure, so nothing is lifted unrecorded), then the lift row is put, once. 404 for no tombstone, 409
    ``already_lifted`` for one lifted already (a concurrent lift included). Returns the lift's fields."""
    key, tombstone, refused = _walk(get, base)
    if not refused:
        if key == base:
            raise NotFoundError(_NONE)
        raise ConflictError(_LIFTED, code='already_lifted')
    if tombstone is None:
        raise ConflictError('Too many erasures and lifts of this person: lift it by hand', code='too_many_cycles')
    lift = {'tombstone_sk': key, 'tombstone_at': _text(tombstone, 'deleted_at'), 'lifted_by': by_sub,
            'lifted_at': now, 'reason': reason, 'person_hash': base.rsplit('#', 1)[-1]}
    record({**lift, 'lift_id': secrets.token_hex(8)})
    try:
        client.put_item(TableName=table, ConditionExpression='attribute_not_exists(pk)', Item={
            'pk': {'S': LIFT_PK}, 'sk': {'S': key}, **{name: {'S': value} for name, value in lift.items()}})
    except ClientError as error:
        if is_conditional_check_failure(error):
            raise ConflictError(_LIFTED, code='already_lifted') from error
        raise
    return lift
