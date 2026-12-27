"""The keys of voc-participants' people and lists: the one place they are spelled (docs/participants.md -> Data
model; docs/multi-workspace.md, the project plan, 3d).

Without a workspace (None) every builder gives exactly the deployment's key: ``PERSON#{id}`` / ``META`` (a person),
``EMAIL#{sha256(email)}`` / ``PERSON`` (its address guard), ``LIST#{id}`` / ``META`` (a list), ``LIST#{id}`` /
``MEMBER#{person}`` and its mirror ``PERSON#{person}`` / ``LIST#{id}`` (a membership), and the ``gsi1`` partitions
``LISTS`` and ``PEOPLE`` that list them. A project's link to a list or a person is ``PROJECT#{project}`` /
``LIST#{id}`` or ``PERSON#{id}`` (shared/project_keys.py ``project_pk``).

Every builder takes ``workspace`` keyword-only with no default (since 7.219.00, S1c-a: the store guard,
shared/test/test_project_workspace_keyword.py), so a call that names no scope fails instead of reaching the
deployment's rows; the deployment's own calls say ``workspace=None``.

Inside a workspace (plumbing since 7.31.00: no route passes one yet) each is the same key inside it
(shared/scoped_keys.py ``scoped_pk``): ``WS#{ws}#PERSON#{id}``, ``WS#{ws}#EMAIL#{sha}``, ``WS#{ws}#LIST#{id}``,
``WS#{ws}#LISTS``, ``WS#{ws}#PEOPLE``, ``WS#{ws}#PROJECT#{project}``. A workspace also keeps an index of the partitions
its people and lists hold, ``WS#{ws}#PARTICIPANTS`` (``participants_index_pk``): one row per list (``LIST#{id}``), per
person (``PERSON#{id}``) and per address guard (``EMAIL#{sha}``), put before a list's ``META`` and in the same
transaction as a person and its guard. A membership or a project link is written only into a list or person a caller
has just read (the routes 404 an unknown id first), so its partition is already listed. A list's and a
person's row stay after they are deleted (opaque ids; a late write into the partition is still found); a guard's row,
which holds the address's hash, goes with an erasure only while no guard of that address is back. So the hard delete finds every one of them with a Query of one partition (jobs/workspace_delete/sweeps.py, the
``participants`` entry) and never a Scan.

The asks (``ASK#{id}`` / ``META``), their recipients (``ASK#{id}`` / ``RCPT#{person}``) and their ``gsi1`` listing
``ASKS`` are the scope's too since 7.454.00 (working): ``WS#{ws}#ASK#{id}``, ``WS#{ws}#ASKS`` (``ask_partition``,
``asks_index_pk``); each ask's partition is listed in the workspace's index before its first row, so the hard delete
reaches it. The daily send counts stay in the deployment's day partition (``SENDCOUNT#{day}``), one sending account:
``COUNT`` every scope's, ``SCOPE#{ws}`` one workspace's under its own cap (8.00.00; shared/participants_asks.py
``claim_send``). The tokens (``TOKEN#{sha}`` / ``RESPONSE``,
``UNSUB``) stay deployment-wide by design, since the emailed link carries the token alone: a workspace's names it in
``workspace_id`` (7.480.00, working) and is listed in the workspace's index first (``token_index_key``), so the hard
delete releases it (only while it names the workspace). The engagement settings have their
workspace form since 7.448.00 (working): ``WS#{ws}#SETTINGS`` / ``engagement`` (shared/participants_settings.py
``settings_key``), which decide who may be added to the workspace (shared/participants_store.py ``upsert_person``).
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Final

from shared.digests import SHA256_HEX_RE, sha256_hex
from shared.project_keys import project_pk
from shared.scoped_keys import scoped_pk

if TYPE_CHECKING:
    from shared.ws_repo import WorkspaceScope

#: The start of a list's partition, and of a membership's mirror in its person's partition.
LIST_PARTITION_PREFIX: Final = 'LIST#'
#: The start of a person's partition, and of a person's link in a project's partition.
PERSON_PARTITION_PREFIX: Final = 'PERSON#'
#: The start of an address guard's partition (``EMAIL#{sha256 of the lower-cased address}``).
_EMAIL_GUARD_PREFIX: Final = 'EMAIL#'
#: The start of an ask's partition (its ``META`` and recipients), and of an ask's mirror in its person's partition.
ASK_PARTITION_PREFIX: Final = 'ASK#'
#: ``gsi1``'s partition of the asks (``gsi1sk`` ``{created_at}#{id}``).
ASKS_PARTITION: Final = 'ASKS'
#: The sort key of a person's or a list's own row, and of an address guard.
META_SORT_KEY: Final = 'META'
EMAIL_GUARD_SORT_KEY: Final = 'PERSON'
#: ``gsi1``'s partitions of the lists (by name) and of the people (by address).
LISTS_PARTITION: Final = 'LISTS'
PEOPLE_PARTITION: Final = 'PEOPLE'
#: A workspace's index of its lists', people's, address guards' and asks' partitions (``WS#{ws}#PARTICIPANTS``).
_PARTICIPANTS_INDEX: Final = 'PARTICIPANTS'
#: The partitions the index may name, by how they start (inside the workspace).
_INDEXED_PREFIXES: Final = (LIST_PARTITION_PREFIX, PERSON_PARTITION_PREFIX, _EMAIL_GUARD_PREFIX, ASK_PARTITION_PREFIX)
#: The start of a token's index row's ``sk`` (``TOKEN#{sha}``): the token's own partition, deployment-wide by design.
TOKEN_INDEX_PREFIX: Final = 'TOKEN#'


def participants_partition(part: str, *, workspace: WorkspaceScope | None) -> str:
    """``part`` itself (the deployment's partition), or the workspace's copy of it (``WS#{ws}#{part}``)."""
    return scoped_pk(workspace, part)


def person_partition(person_id: str, *, workspace: WorkspaceScope | None) -> str:
    """A person's partition: its ``META``, its list mirrors (``LIST#{id}``) and its ask mirrors (``ASK#{id}``)."""
    return participants_partition(f'{PERSON_PARTITION_PREFIX}{person_id}', workspace=workspace)


def person_key(person_id: str, *, workspace: WorkspaceScope | None) -> dict[str, str]:
    return {'pk': person_partition(person_id, workspace=workspace), 'sk': META_SORT_KEY}


def email_guard_key(email_lc: str, *, workspace: WorkspaceScope | None) -> dict[str, str]:
    """The uniqueness guard of an address: one person per address in the scope."""
    return {'pk': participants_partition(f'{_EMAIL_GUARD_PREFIX}{sha256_hex(email_lc)}', workspace=workspace),
            'sk': EMAIL_GUARD_SORT_KEY}


def people_index_pk(*, workspace: WorkspaceScope | None) -> str:
    """``gsi1``'s partition of the scope's people (``gsi1sk`` the lower-cased address)."""
    return participants_partition(PEOPLE_PARTITION, workspace=workspace)


def list_partition(list_id: str, *, workspace: WorkspaceScope | None) -> str:
    """A list's partition: its ``META`` and its members (``MEMBER#{person}``)."""
    return participants_partition(f'{LIST_PARTITION_PREFIX}{list_id}', workspace=workspace)


def list_key(list_id: str, *, workspace: WorkspaceScope | None) -> dict[str, str]:
    return {'pk': list_partition(list_id, workspace=workspace), 'sk': META_SORT_KEY}


def lists_index_pk(*, workspace: WorkspaceScope | None) -> str:
    """``gsi1``'s partition of the scope's lists (``gsi1sk`` the lower-cased name)."""
    return participants_partition(LISTS_PARTITION, workspace=workspace)


def list_members(list_id: str, *, workspace: WorkspaceScope | None) -> tuple[str, str]:
    """Where a list's members are: its partition, and the sort-key start of a membership (``MEMBER#``)."""
    return list_partition(list_id, workspace=workspace), 'MEMBER#'


def member_key(list_id: str, person_id: str, *, workspace: WorkspaceScope | None) -> dict[str, str]:
    """A membership, the list's side."""
    partition, prefix = list_members(list_id, workspace=workspace)
    return {'pk': partition, 'sk': f'{prefix}{person_id}'}


def membership_key(person_id: str, list_id: str, *, workspace: WorkspaceScope | None) -> dict[str, str]:
    """A membership's mirror, the person's side."""
    return {'pk': person_partition(person_id, workspace=workspace), 'sk': f'{LIST_PARTITION_PREFIX}{list_id}'}


def project_link_key(project_id: str, kind: str, target_id: str, *,
                     workspace: WorkspaceScope | None) -> dict[str, str]:
    """A project's link to a list (``kind`` ``LIST``) or a person (``PERSON``), in the project's partition."""
    return {'pk': project_pk(project_id, workspace=workspace), 'sk': f'{kind}#{target_id}'}


def ask_partition(ask_id: str, *, workspace: WorkspaceScope | None) -> str:
    """An ask's partition: its ``META`` and its recipients (``RCPT#{person}``)."""
    return participants_partition(f'{ASK_PARTITION_PREFIX}{ask_id}', workspace=workspace)


def asks_index_pk(*, workspace: WorkspaceScope | None) -> str:
    """``gsi1``'s partition of the scope's asks (``gsi1sk`` ``{created_at}#{id}``, newest last)."""
    return participants_partition(ASKS_PARTITION, workspace=workspace)



def participants_index_pk(*, workspace: WorkspaceScope) -> str:
    """The workspace's index of its lists', people's, address guards' and asks' partitions: ``WS#{ws}#PARTICIPANTS`` (a
    workspace only)."""
    return workspace.key(_PARTICIPANTS_INDEX)


def token_index_key(token_hash: str, *, workspace: WorkspaceScope) -> dict[str, str]:
    """The index row naming a token of the workspace (``WS#{ws}#PARTICIPANTS`` / ``TOKEN#{sha}``), written before the
    token's own row, so the hard delete's token sweep releases every one (7.480.00). ValueError for anything but a
    token's hash (64 lowercase hex)."""
    if not SHA256_HEX_RE.fullmatch(token_hash):
        raise ValueError("a token's index row names a token's hash")
    return {'pk': participants_index_pk(workspace=workspace), 'sk': f'{TOKEN_INDEX_PREFIX}{token_hash}'}


def indexed_token(row: Mapping[str, object]) -> str | None:
    """The token hash an index row names (``TOKEN#{sha}``), or None for any other row (a partition's, or a malformed
    one: never a token's)."""
    sort_key = row.get('sk')
    if not isinstance(sort_key, str) or not sort_key.startswith(TOKEN_INDEX_PREFIX):
        return None
    token_hash = sort_key.removeprefix(TOKEN_INDEX_PREFIX)
    return token_hash if SHA256_HEX_RE.fullmatch(token_hash) else None


def participants_index_key(partition: str, *, workspace: WorkspaceScope) -> dict[str, str]:
    """The index row naming ``partition`` (one of the workspace's ``LIST#``, ``PERSON#``, ``EMAIL#`` or ``ASK#`` partitions):
    ``WS#{ws}#PARTICIPANTS`` / the partition without the workspace's prefix. ValueError for any other partition."""
    suffix = partition.removeprefix(workspace.prefix) if workspace.owns(partition) else ''
    if not any(suffix.startswith(prefix) and len(suffix) > len(prefix) for prefix in _INDEXED_PREFIXES):
        raise ValueError('the participants index names a list, a person, an address guard or an ask of its workspace')
    return {'pk': participants_index_pk(workspace=workspace), 'sk': suffix}


def indexed_partitions(row: Mapping[str, object], *, workspace: WorkspaceScope) -> list[str]:
    """The partition an index row names (its ``sk`` inside the workspace), or none for a row that names no list, ask,
    person or address guard. A ``#`` in the rest still names a partition inside the workspace (its prefix is fixed)."""
    sort_key = row.get('sk')
    if not isinstance(sort_key, str) or not any(
            sort_key.startswith(prefix) and len(sort_key) > len(prefix) for prefix in _INDEXED_PREFIXES):
        return []
    return [participants_partition(sort_key, workspace=workspace)]
