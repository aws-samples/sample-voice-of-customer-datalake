"""A workspace's participants in its export (8.00.00, docs/multi-workspace.md "Export and delete"; docs/participants.md
"Data model").

* ``participants``, in two stages, each a Query of one of the workspace's own partitions of voc-participants:

  1. ``settings``: ``WS#{ws}#SETTINGS`` (shared/participants_settings.py ``settings_partition``): its engagement
     settings (``engagement``: company domains, whether people outside them may be added, the daily send cap, the
     sender's name, who saved them by member id) and its boards' sign-up audience (``board_audience``, derived from its
     boards: whether a company or an ``anyone`` board is open, and the ``list`` boards' domains and addresses);
  2. ``index``: the workspace's index of its people's, lists' and asks' partitions (``WS#{ws}#PARTICIPANTS``,
     shared/participants_keys.py ``participants_index_pk``, the one the hard delete sweeps), a page of at most
     ``INDEX_PAGE`` rows at a time, then each partition it names, a page of rows at a time: a person
     (``PERSON#{id}``: its ``META`` and its mirrors of the lists and asks it is in), a list (``LIST#{id}``: its ``META``
     and its members) and an ask (``ASK#{id}``: its ``META`` and its recipients). An address guard the index names
     (``EMAIL#{sha}``: the hash of a person's address) is never read, nor a token's row (``TOKEN#{sha}``, which the
     index names too): a hash of a person's value could confirm a guessed one. An index row naming nothing of these is
     skipped and counted.

Each row goes out with only the fields its kind lists (``FIELDS``), an allowlist: a person as the participants API
shows it (its address, name, company, title, notes, tags, status, origin and the lists it is in), a list and an ask as
the API shows them, a membership's and a recipient's own fields. So never a person's lower-cased address or its token
hashes, an ask's sender address (its Reply-To) or link base, or any field a writer adds later (``LEFT_OUT`` names the
decided rest). A row of a kind not listed is skipped and counted (``SKIPPED``). The people's addresses are the
workspace's own collaboration data, exported as the members' are; a person's erasure deletes their rows (and the
workspace's earlier exports), so an export after it holds none of them.

A project's links to the lists and people are in ``project_lists`` (projects.py). The cursor carries the stage, the
index's key (``reg``, ``reg_done``), the partitions still to do of its page (``todo``, their names inside the
workspace) and the Query's key (``start``), each checked before it reaches a key (``check_cursor``); the workspace
layer checks every key again.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Final

from jobs.workspace_export.pages import Page, classified_rows, items, last_key, only, start
from shared.participants_keys import (
    ASK_PARTITION_PREFIX,
    EMAIL_GUARD_PREFIX,
    LIST_PARTITION_PREFIX,
    META_SORT_KEY,
    PERSON_PARTITION_PREFIX,
    TOKEN_INDEX_PREFIX,
    participants_index_pk,
    participants_partition,
)
from shared.participants_settings import BOARD_AUDIENCE_KEY, SETTINGS_KEY, settings_partition
from shared.ws_repo import WorkspaceScope, WorkspaceTable

__all__ = ['ENTITIES', 'NOT_LISTED', 'SKIPPED', 'ParticipantsSource', 'check_cursor']

ENTITIES: Final = ('participants',)
#: The stages of the entity, in order.
STAGES: Final = ('settings', 'index')
#: How many index rows one Query reads (their names carried in the cursor, ``todo``).
INDEX_PAGE: Final = 100
#: The longest index name a cursor may carry (a partition's name inside the workspace: a kind and an id).
_MAX_NAME: Final = 128
#: Rows of a listed partition of a kind not listed: skipped, counted.
SKIPPED: Final = 'participants_rows_skipped'
#: Index rows naming no person, list or ask (an address guard's and a token's are not counted: never read by design).
NOT_LISTED: Final = 'participants_index_rows_skipped'
#: The index's rows the export never follows (an address guard, a token): hashes of a person's values.
_NEVER_READ: Final = (EMAIL_GUARD_PREFIX, TOKEN_INDEX_PREFIX)
#: The partitions the export reads, by how their name starts inside the workspace.
_READ_PREFIXES: Final = (PERSON_PARTITION_PREFIX, LIST_PARTITION_PREFIX, ASK_PARTITION_PREFIX)

ENGAGEMENT_FIELDS: Final = ('pk', 'sk', 'company_domains', 'allow_external_people', 'daily_send_cap', 'sender_name',
                            'updated_at', 'updated_by')
AUDIENCE_FIELDS: Final = ('pk', 'sk', 'company', 'anyone', 'domains', 'emails', 'updated_at')
PERSON_FIELDS: Final = ('pk', 'sk', 'person_id', 'email', 'name', 'company', 'title', 'notes', 'tags', 'status',
                        'origin', 'list_ids', 'created_at', 'created_by', 'updated_at', 'unsubscribed_at')
LIST_FIELDS: Final = ('pk', 'sk', 'list_id', 'name', 'description', 'kind', 'member_count', 'created_at',
                      'created_by', 'updated_at')
ASK_FIELDS: Final = ('pk', 'sk', 'ask_id', 'subject', 'message', 'project_id', 'link', 'status', 'counts',
                     'created_at', 'created_by', 'updated_at', 'cancelled_at')
#: A membership's mirror in its person's partition, and an ask's.
LIST_MIRROR_FIELDS: Final = ('pk', 'sk', 'list_id', 'added_at')
ASK_MIRROR_FIELDS: Final = ('pk', 'sk', 'ask_id', 'added_at')
MEMBER_FIELDS: Final = ('pk', 'sk', 'person_id', 'added_at', 'added_by')
RECIPIENT_FIELDS: Final = ('pk', 'sk', 'person_id', 'status', 'sent_at', 'responded_at', 'error')
#: A row kind: its ``sk`` (or how its ``sk`` starts, when the flag is true) and the fields it exports.
_Kinds = tuple[tuple[str, bool, tuple[str, ...]], ...]
#: The fields each row kind exports, by its partition's kind and its ``sk``: a fixed ``sk`` or how it starts.
FIELDS: Final[Mapping[str, _Kinds]] = {
    'SETTINGS': ((SETTINGS_KEY['sk'], False, ENGAGEMENT_FIELDS), (BOARD_AUDIENCE_KEY['sk'], False, AUDIENCE_FIELDS)),
    PERSON_PARTITION_PREFIX: ((META_SORT_KEY, False, PERSON_FIELDS), (LIST_PARTITION_PREFIX, True, LIST_MIRROR_FIELDS),
                              (ASK_PARTITION_PREFIX, True, ASK_MIRROR_FIELDS)),
    LIST_PARTITION_PREFIX: ((META_SORT_KEY, False, LIST_FIELDS), ('MEMBER#', True, MEMBER_FIELDS)),
    ASK_PARTITION_PREFIX: ((META_SORT_KEY, False, ASK_FIELDS), ('RCPT#', True, RECIPIENT_FIELDS)),
}
#: What the writers set that the export leaves out, by row kind, each decided (the module doc): a person's lower-cased
#: address (derived), its token hashes and its project ids (an erasure's bookkeeping; the links are in project_lists),
#: a list's project ids, an ask's sender address, link base, the sender a cap counts and who cancelled it (none shown
#: by the API), a recipient's token hash, and every listing index's keys.
LEFT_OUT: Final[Mapping[str, frozenset[str]]] = {
    'PERSON': frozenset({'email_lc', 'token_hashes', 'unsub_token_hash', 'project_ids', 'gsi1pk', 'gsi1sk'}),
    'LIST': frozenset({'project_ids', 'gsi1pk', 'gsi1sk'}),
    'ASK': frozenset({'created_by_email', 'api_base', 'cap_sender', 'cancelled_by', 'gsi1pk', 'gsi1sk'}),
    'RCPT': frozenset({'response_token_hash'}),
}


def _read_name(name: object) -> bool:
    """Whether ``name`` (an index row's ``sk``: a partition's name inside the workspace) is one the export reads."""
    return isinstance(name, str) and len(name) <= _MAX_NAME and any(
        name.startswith(prefix) and len(name) > len(prefix) for prefix in _READ_PREFIXES)


def check_cursor(cursor: Mapping[str, Any]) -> None:
    """A carried ``participants`` cursor: a known stage, ``todo`` a page of names the export reads, ``reg_done`` a
    flag, ``reg`` and ``start`` a key or none; ValueError otherwise (a run state no release wrote), before any of it
    reaches a key."""
    if cursor.get('stage', STAGES[0]) not in STAGES:
        raise ValueError('the participants cursor names no stage')
    todo = cursor.get('todo') or []
    if not isinstance(todo, list) or len(todo) > INDEX_PAGE or not all(_read_name(name) for name in todo):
        raise ValueError("the participants cursor's todo is not a page of partitions")
    if not isinstance(cursor.get('reg_done', False), bool):
        raise ValueError("the participants cursor's reg_done is not a flag")
    for carried in ('reg', 'start'):
        if cursor.get(carried) is not None and not isinstance(cursor.get(carried), Mapping):
            raise ValueError(f"the participants cursor's {carried} is not a key")


def _is_kind(sort_key: str, listed: str, is_prefix: bool) -> bool:
    """Whether a row's ``sort_key`` is the kind ``listed`` names: equal to it, or starting with it."""
    return sort_key.startswith(listed) if is_prefix else sort_key == listed


def _kind_shown(kinds: _Kinds) -> Callable[[dict[str, Any]], dict[str, Any] | None]:
    """A row of a partition holding ``kinds`` as it exports, or None for a kind not listed."""
    def shown(item: dict[str, Any]) -> dict[str, Any] | None:
        sort_key = str(item.get('sk') or '')
        return next((only(item, fields) for listed, is_prefix, fields in kinds
                     if _is_kind(sort_key, listed, is_prefix)), None)
    return shown


def _partition_kind(name: str) -> str:
    """The kind of a read partition (``_read_name``): how its name starts."""
    return next(prefix for prefix in _READ_PREFIXES if name.startswith(prefix))


class ParticipantsSource:
    """One workspace's participants, through its view of voc-participants."""

    def __init__(self, scope: WorkspaceScope, participants: WorkspaceTable | None) -> None:
        self.scope = scope
        self._participants = participants

    def page(self, _entity: str, cursor: Mapping[str, Any]) -> Page:
        """One page: the settings' rows, the index's next page (no rows) or one page of the first partition to do."""
        check_cursor(cursor)
        table = self._participants
        if table is None:
            return Page([], None)
        if cursor.get('stage', STAGES[0]) == 'settings':
            partition = settings_partition(workspace=self.scope)
            done = {'stage': 'index', 'reg': None, 'reg_done': False, 'todo': [], 'start': None}
            return self._rows(table, partition, FIELDS['SETTINGS'], {'stage': 'settings'}, cursor.get('start'), done)
        todo = list(cursor.get('todo') or [])
        here = {'stage': 'index', 'reg': cursor.get('reg'), 'reg_done': bool(cursor.get('reg_done'))}
        if not todo:
            return self._index_page(table, here)
        name = str(todo[0])
        return self._rows(table, participants_partition(name, workspace=self.scope), FIELDS[_partition_kind(name)],
                          {**here, 'todo': todo}, cursor.get('start'), {**here, 'todo': todo[1:], 'start': None})

    def _rows(self, table: WorkspaceTable, partition: str, kinds: _Kinds, here: dict[str, Any], row_start: object,
              done: dict[str, Any]) -> Page:
        """One page of ``partition``'s rows of the listed kinds, then ``done``."""
        page = table.query('pk', partition, **start(row_start))
        rows, skipped = classified_rows(page, _kind_shown(kinds), here, SKIPPED)
        following = last_key(page)
        return Page(rows, {**here, 'start': following} if following else done, {SKIPPED: skipped} if skipped else {})

    def _index_page(self, table: WorkspaceTable, here: dict[str, Any]) -> Page:
        """The index's next page: the partitions it names that the export reads; None once the index is done."""
        if here['reg_done']:
            return Page([], None)
        page = table.query('pk', participants_index_pk(workspace=self.scope), Limit=INDEX_PAGE, ConsistentRead=True,
                           **start(here['reg']))
        names = [item.get('sk') for item in items(page)]
        todo = [str(name) for name in names if _read_name(name)]
        unlisted = sum(1 for name in names if not _read_name(name)
                       and not (isinstance(name, str) and name.startswith(_NEVER_READ)))
        following = last_key(page)
        return Page([], {'stage': 'index', 'reg': following, 'reg_done': following is None, 'todo': todo,
                         'start': None}, {NOT_LISTED: unlisted} if unlisted else {})
