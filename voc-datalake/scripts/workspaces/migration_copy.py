"""3h-M2d, the copy's engine (docs/multi-workspace.md, "Counts, digests and checkpoints"): a step's families of the
deployment's scope copied into ``default``'s keys, page by page, resumable, checked by count and by keyed digest.
The steps in scripts/workspaces/migrate_copy.py call it; this module holds the decisions, every store injected.

- **Rewrite** (``copied_item``): the walked table's partition attributes (``TABLE_PARTITION_ATTRIBUTES``: in
  voc-aggregates ``pk`` and ``metric_type``; never another table's, such as voc-watermarks' ``source``, which in
  voc-aggregates is plain data) under default's prefix (``WS#{d}#…``, shared/scoped_keys.py ``scoped_pk``); the sort
  key and every other attribute as they are; then the migration's own two: ``migrated_from`` (the source item's
  keys) and ``migrated_at`` (shared/migration_writes.py ``MIGRATED_AT``, the stream consumers' marker: the copy wakes
  no consumer). A partition attribute already naming a workspace is refused (``ItemNamesWorkspace``). A table whose
  rows carry a scope of their own (``SOURCE_SCOPES``: voc-engineering's ``WS#default#``) gets default's prefix in
  that scope's place, and a key without it is refused (``scope_missing``).
- **Writes** (``copy_page``): each item put only if its key is new, so a rerun writes nothing twice. A refused put is
  compared with the item there, by the canonical form (``canonical``: the migration's two attributes left out):
  equal is ``already``; the migration's own earlier copy of a source item that changed since (its ``migrated_from``
  the same) is ``changed``, left as it is for M3's delta, which copies what changed since M2 (the deployment keeps
  serving while M2 runs); anything else stops the family, named (``FamilyDiffers``), and the item there is never
  overwritten (the design's "whose item it is").
- **Digests** (``keyed_digest``): HMAC-SHA-256 under the migration's own data key (never a plain hash stored), over
  the canonical form of the item default holds; one per item, kept in the page's digest records (``digest_records``:
  one per page and family, packed bytes, a page at most ``SCAN_LIMIT`` items so one record fits DynamoDB's item),
  written before the page's checkpoint, never printed or logged.
- **Checkpoint** (``checkpoint_row``, ``resumed``): one row per table and step in default's control partition
  (voc-workspaces ``WS#{d}`` / ``MIGRATION#{table}#{step}``): the Scan's cursor, each family's counts, the pages walked,
  the release, when, and whether the walk is done; never the operator (the deployment's run record holds who ran
  it). A run resumes from it; a page is redone whole (its puts are conditional, its digest records overwritten). The
  row holds item keys (the cursor) and is secret: never printed.
- **Counts** (``Counts``): read = copied + already + changed, per family, by construction; a family that stopped says
  so, never a partial pass.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import sys
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, ClassVar, Final

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # migration_families, beside this module

import migration_families  # each table's key attributes, the one map M1 reads them from

from email_intake.state import DIRECTORY_MARGIN as INTAKE_DIRECTORY_MARGIN
from shared.agent_ids import AGENT_ID_RE, RUN_ID_RE, WORKFLOW_ID_RE
from shared.conversations import CONVERSANT_FIRST_AT, USER_PARTITION_PREFIX, conversant_key
from shared.email_intake_keys import directory_key as intake_directory_key
from shared.email_intake_settings import EMAIL_INTAKE_SOURCE
from shared.engineering_settings_rows import REGISTRY_PREFIX as ENGINEERING_REGISTRY_PREFIX
from shared.engineering_settings_rows import history_partition, setting_partition
from shared.migration_writes import MIGRATED_AT, MIGRATED_FROM
from shared.participants_keys import participants_index_key
from shared.radar_keys import owned_row
from shared.ws_repo import WorkspaceScope, agent_registry_pk, user_context_owners_pk, watermark_directory_key

#: The engineering settings partitions the ``engineering_settings`` family copies (shared/engineering_settings_rows.py):
#: the hard cap's and (stream A4) the setup guide's.
ENGINEERING_SETTINGS: Final = 'engineering'
ENGINEERING_SETUP: Final = 'engineering_setup'
#: The copied item's source keys (``MIGRATED_FROM``, shared/migration_writes.py), its table's key attributes
#: (``table_keys``: ``{'pk': …, 'sk': …}``, or ``{'source': …}`` in voc-watermarks), beside ``migrated_at``; no digest
#: reads either.
MIGRATION_ATTRIBUTES: Final = (MIGRATED_FROM, MIGRATED_AT)
#: Each walked table's partition attributes, the ones the copy rewrites (shared/ws_repo.py ``PARTITION_ATTRIBUTES``
#: holds every table's at once: ``source`` is voc-watermarks' key and voc-aggregates' data). A table not listed is
#: not copied yet (its slice lists it).
TABLE_PARTITION_ATTRIBUTES: Final[Mapping[str, tuple[str, ...]]] = {
    'voc-aggregates': ('pk', 'metric_type'),
    # voc-participants (M2 #6): ``pk``, and ``gsi1pk``, the ``LISTS`` / ``PEOPLE`` partitions of its listing index
    # (shared/participants_keys.py), so a copied list or person is found in default's own listing.
    'voc-participants': ('pk', 'gsi1pk'),
    # voc-projects (the projects' wave, P1): ``pk``, and ``gsi1pk``, its one index's partition (``TYPE#PROJECT``, a
    # project's ``PROJECT#{id}#DOCUMENTS`` / ``#PERSONAS``: migration_projects.py ``check_listing_index``; the company
    # persona library's personas ``PROJECT#company_personas#PERSONAS``, its ``META`` none, left without one).
    'voc-projects': ('pk', 'gsi1pk'),
    # voc-memory (M2 #3): ``pk``, and ``gsi1pk``, a memory's status partition (shared/memory_store.py
    # ``status_partition``: a workspace's is ``WS#{ws}#MEMSTATUS#…``), so default's memories rank and list in default's
    # own index partitions.
    'voc-memory': ('pk', 'gsi1pk'),
    # voc-conversations (M2 #4): ``pk``, and (8.00.00, decision #4) ``scope_kind``, the partition of its
    # ``gsi2-by-scope-kind-updated-at`` (``assistant`` to ``WS#{d}#assistant``, shared/conversations.py ``scope_kind``),
    # so a copied conversation is counted in default's own scope. Its ``gsi1-by-kind-updated-at`` is keyed by ``kind``
    # and ``updated_at``, no scope's partition, so a copy keeps them as they are.
    'voc-conversations': ('pk', 'scope_kind'),
    # voc-watermarks (M2, plugins and watermarks): ``source``, its one key (``{plugin}#{key}`` to
    # ``WS#{d}#{plugin}#{key}``, shared/ws_repo.py ``watermark_key``).
    'voc-watermarks': ('source',),
    # voc-feedback (M2h2): ``pk`` and the six index partitions, each as shared/feedback_partitions.py builds it in a
    # workspace (``WS#{d}#DATE#…`` to ``WS#{d}#CHANNEL#…``, and 8.00.00's ``WS#{d}#RDATE#…``), so default's readers and
    # its hard delete find the copies.
    'voc-feedback': ('pk', 'gsi1pk', 'gsi2pk', 'gsi3pk', 'gsi4pk', 'gsi5pk', 'gsi6pk'),
    # voc-engineering (3g3-c Option A, M2's engineering step): ``pk`` only; the table has no index.
    'voc-engineering': ('pk',),
    # voc-agents (3g3-c Option A, M2's engineering-agents step): ``pk``, and ``gsi1pk``, its listing index's partition
    # (core-stack.ts ``gsi1-by-agents-listing``), which no engineering row sets (a copied one naming none is kept so).
    'voc-agents': ('pk', 'gsi1pk'),
    # voc-radar (M2's radar step): ``pk`` only; the table has no index (shared/radar_store.py).
    'voc-radar': ('pk',),
    # voc-feature-requests (B5, M2's feature-boards step): ``pk``, and ``gsi1pk``, its listing index's partition (the
    # boards' ``BOARDS``, the requests' ``FRS``: shared/feature_boards_store.py ``boards_partition``,
    # feature_requests_store.py ``requests_partition``), so a copied board or request is in default's own listing.
    'voc-feature-requests': ('pk', 'gsi1pk'),
}
#: A table whose deployment rows already carry a scope of their own in the partition key: the engineering agents'
#: literal ``WS#default#…`` (lambda/engineering/connectors/identity.py ``WORKSPACE``), which is no workspace's.
#: The copy puts default's prefix in its place (``WS#default#RUN#r`` to ``WS#{d}#RUN#r``), never in front of it; a
#: partition value without that scope is refused (``scope_missing``), never prefixed twice.
SOURCE_SCOPES: Final[Mapping[str, str]] = {'voc-engineering': 'WS#default#'}
SCOPE_MISSING: Final = 'scope_missing'
#: A family whose partition names the engineering scope after a head of its own, not as ``WS#``: voc-agents'
#: ``CONNECTIONS#default…``, ``ISSUE_RUN#default`` and ``ISSUE_TRIAGE#default`` (shared/engineering_agent_runs.py,
#: shared/agents_store.py). The copy puts default's id in the scope's place in ``pk`` (``CONNECTIONS#default#CI#c`` to
#: ``CONNECTIONS#{d}#CI#c``), the form those modules build once the scope switch is in (it builds every one of these
#: literals, ``identity.WORKSPACE``, agents_store.py's ``ISSUE_RUN_PK`` and ``ISSUE_TRIAGE_PK``,
#: engineering_agent_runs.py's ``CONNECTIONS_PARTITION``, from the one scope); a ``pk`` no head with the scope begins
#: is refused (``scope_missing``), and so is any other partition attribute such a row holds (``index_not_placed``: no
#: engineering row sets the listing index, so one that does is not this rule's).
SCOPED_HEADS: Final[Mapping[tuple[str, str], tuple[str, ...]]] = {
    ('voc-agents', 'engineering'): ('CONNECTIONS#', 'ISSUE_RUN#', 'ISSUE_TRIAGE#')}
ENGINEERING_SCOPE: Final = 'default'
INDEX_NOT_PLACED: Final = 'index_not_placed'
#: (8.00.00, stream A4) A family whose rows of a deployment partition go to another partition of default's, their sort
#: keys as they are: the engineering settings' history written before 8.00.00 (``SETTINGS#engineering`` and
#: ``SETTINGS#engineering_setup`` / ``LOG#…``, migration_families.py's ``engineering_audit`` forms) into default's
#: history partitions (shared/engineering_settings_rows.py ``history_partition``:
#: ``WS#{d}#AUDIT#engineering#settings#<which>``), where the history written since goes and default's export reads it.
#: Any other partition of the family is copied under default's prefix as it is.
REKEYED: Final[Mapping[tuple[str, str], Mapping[str, str]]] = {
    ('voc-agents', 'engineering_audit'): {setting_partition(which, None): history_partition(which, None)
                                          for which in (ENGINEERING_SETTINGS, ENGINEERING_SETUP)}}
DEFAULT_TABLE_KEYS: Final = migration_families.DEFAULT_KEYS


def table_keys(table: str) -> tuple[str, ...]:
    """``table``'s key attributes, partition first: migration_families.py ``KEY_ATTRIBUTES`` (``source`` in
    voc-watermarks), else ``pk`` and ``sk``."""
    return migration_families.KEY_ATTRIBUTES.get(table, DEFAULT_TABLE_KEYS)
#: The checkpoint row's sort key in default's control partition: ``MIGRATION#{table}#{step}``.
CHECKPOINT_PREFIX: Final = 'MIGRATION#'
#: The items one Scan page reads at most (``Limit``), so one page's row digests of a family fit one record: 5,000 x 32
#: bytes is 160 KB, far under DynamoDB's 400 KB item. One record per page and family, never split in parts, so a
#: page redone overwrites its records exactly and leaves none behind (its object parts aside: a page redone with
#: fewer leaves its earlier last part, which its record's part count leaves unread). A family's object digests, which
#: one page's rows may name more of than there are rows, go in part records of their own (``OBJECT_PART``,
#: ``digest_records``).
SCAN_LIMIT: Final = 5000
DIGEST_BYTES: Final = 32
#: The object (or missing object) digests one part record holds at most: as many as a page's rows, 160 KB, since one
#: page's rows may name more objects than there are rows (``digest_records``).
OBJECT_PART: Final = SCAN_LIMIT


class FamilyDiffers(Exception):
    """A refused put found another item at default's key: the family stops, named, nothing overwritten."""

    def __init__(self, family: str) -> None:
        super().__init__(f'the family {family} holds a different item at a key the copy writes: stopped')
        self.family = family


class ItemNamesWorkspace(ValueError):
    """An item of the deployment's scope whose partition attribute already names a workspace: never copied."""

    def __init__(self, family: str) -> None:
        super().__init__(f'an item of the family {family} names a workspace key: not copied')
        self.family = family


def _head_rescoped(value: str, heads: Sequence[str], family: str, ws: str) -> str:
    """``value`` with ``ws`` in place of the engineering scope after its head (``SCOPED_HEADS``); ItemRefused
    (``scope_missing``) for a value no head with the scope begins, whole or followed by ``#``."""
    for head in heads:
        named = f'{head}{ENGINEERING_SCOPE}'
        if value == named or value.startswith(f'{named}#'):
            return f'{head}{ws}{value[len(named):]}'
    raise ItemRefused(family, SCOPE_MISSING)


def default_prefix(ws: str) -> str:
    """Default's key prefix, as the workspace layer builds every key of a scope (shared/ws_repo.py
    ``WorkspaceScope.prefix``); ValueError for a text that is not a workspace id."""
    return WorkspaceScope(ws).prefix


def copied_item(item: Mapping[str, Any], table: str, family: str, ws: str, at: str) -> dict[str, Any]:
    """The item as default holds it: each of ``table``'s partition attributes that is text under default's prefix (its
    ``pk`` first moved to the partition ``REKEYED`` names, for a family that has one), every other attribute as it is
    (a copy's own two replaced), then the migration's two attributes."""
    prefix, rewritten = default_prefix(ws), TABLE_PARTITION_ATTRIBUTES[table]
    scope, heads = SOURCE_SCOPES.get(table), SCOPED_HEADS.get((table, family))
    rekeyed = REKEYED.get((table, family), {})
    copied: dict[str, Any] = {}
    for name, value in item.items():
        if name in rewritten and isinstance(value, str):
            if heads is not None:
                if name != 'pk':
                    raise ItemRefused(family, INDEX_NOT_PLACED)
                copied[name] = _head_rescoped(value, heads, family, ws)
            elif scope is not None:
                if not value.startswith(scope):
                    raise ItemRefused(family, SCOPE_MISSING)
                copied[name] = prefix + value[len(scope):]
            elif value.startswith('WS#'):
                raise ItemNamesWorkspace(family)
            else:
                copied[name] = prefix + (rekeyed.get(value, value) if name == 'pk' else value)
        else:
            copied[name] = value
    copied[MIGRATED_FROM] = {name: item.get(name, '') for name in table_keys(table)}
    copied[MIGRATED_AT] = at
    return copied


def _typed(value: Any) -> Any:
    """A DynamoDB value in a stable, typed JSON form (each value tagged by its type, as DynamoDB's own JSON is, so no
    two different values share a form): exact numbers as text, sets sorted, binary as hex."""
    if value is None:
        return {'NULL': True}
    if isinstance(value, bool):
        return {'BOOL': value}
    if isinstance(value, str):
        return {'S': value}
    if isinstance(value, (Decimal, int, float)):
        return {'N': str(value)}
    raw = getattr(value, 'value', value)  # boto3's Binary holds its bytes in ``value``
    if isinstance(raw, (bytes, bytearray)):
        return {'B': bytes(raw).hex()}
    if isinstance(value, Mapping):
        return {'M': {str(key): _typed(member) for key, member in value.items()}}
    if isinstance(value, (set, frozenset)):
        return {'SET': sorted((_typed(member) for member in value), key=lambda member: json.dumps(member, sort_keys=True))}
    if isinstance(value, (list, tuple)):
        return {'L': [_typed(member) for member in value]}
    raise TypeError(f'a value of type {type(value).__name__} has no canonical form')


def canonical(item: Mapping[str, Any]) -> str:
    """The item's canonical JSON without the migration's attributes: what the compare and every digest read."""
    kept = {name: _typed(value) for name, value in item.items() if name not in MIGRATION_ATTRIBUTES}
    return json.dumps(kept, sort_keys=True, separators=(',', ':'), ensure_ascii=False)


def keyed_digest(key: bytes, text: str) -> str:
    """HMAC-SHA-256 of ``text`` under the migration's data key, hex. Never a plain hash stored (the design's rule)."""
    if not key:
        raise ValueError('a keyed digest needs the migration key')
    return hmac.new(key, text.encode('utf-8'), hashlib.sha256).hexdigest()


@dataclass
class Counts:
    """One family's counts so far: read, copied, already there (equal), changed since an earlier copy (left for M3's
    delta), and the digests of the items default now holds, this page's."""

    read: int = 0
    copied: int = 0
    already: int = 0
    changed: int = 0
    #: A family with a listing row (``LISTINGS``): its rows put new, or already there (a store's own, or an earlier
    #: run's); counted, and shown, only for such a family.
    lists: bool = False
    listed: int = 0
    listed_already: int = 0
    digests: list[str] = field(default_factory=list)
    #: A family whose rows name objects the step copies (migration_objects.py): each object copied, already there
    #: (equal), changed since an earlier copy (left for M3's delta), or missing in the deployment, and this page's
    #: object digests; counted, and shown, only for such a step.
    objects: bool = False
    objects_copied: int = 0
    objects_already: int = 0
    objects_changed: int = 0
    objects_missing: int = 0
    #: Gone from the deployment since an earlier run copied it: its copy left at its key for M3's delta.
    objects_removed: int = 0
    object_digests: list[str] = field(default_factory=list)
    #: This page's missing objects, each a keyed digest of its copy's key (migration_objects.py ``missing_digest``).
    missing_digests: list[str] = field(default_factory=list)
    #: M3's delta pass (``walk_step``): the migration's own copies of a source changed since, put again over
    #: themselves (``copy_page``'s ``replace``); counted, and shown, only in that pass, where ``changed`` stays 0 for
    #: every one put again.
    delta: bool = False
    recopied: int = 0
    #: In that pass, a row's object whose source changed since its copy, put again over it (migration_objects.py
    #: ``RECOPIED``); counted, and shown, only for a step whose rows name objects.
    objects_recopied: int = 0

    #: A family whose copies carry a mark the report counts (``COUNTED_MARKS``: the attribute, the count's name): each
    #: item read whose copy holds it true, copied or already there; counted, and shown, only for such a family.
    mark: tuple[str, str] | None = None
    marked: int = 0

    def as_row(self) -> dict[str, int]:
        row = {'read': self.read, 'copied': self.copied, 'already': self.already, 'changed': self.changed}
        if self.mark is not None:
            row = {**row, self.mark[1]: self.marked}
        if self.delta:
            row['recopied'] = self.recopied
        if self.lists:
            row = {**row, 'listed': self.listed, 'listed_already': self.listed_already}
        if self.objects:
            row = {**row, 'objects_copied': self.objects_copied, 'objects_already': self.objects_already,
                   'objects_changed': self.objects_changed, 'objects_missing': self.objects_missing,
                   'objects_removed': self.objects_removed}
            if self.delta:
                row['objects_recopied'] = self.objects_recopied
        return row


def _ours(there: Mapping[str, Any], copied: Mapping[str, Any]) -> bool:
    """Whether the item at default's key is the migration's own earlier copy of the same source item: its
    ``migrated_from`` names the same source keys, with ``migrated_at`` beside it. While default is ``migrating`` the
    migration is not its only writer: the erasure by email takes a person out of default's copies in place, and its
    re-key of a copied +1 PUTS a row this accepts (jobs/retention/boards_rekey.py ``_copy_marker``): de-identified, at
    the new key one erasure gives the deployment's +1 too, its ``migrated_from`` rewritten to that key. Taking it for
    the migration's own is safe: it is the copy of that same, re-keyed source, holding nothing of the person, and M3's
    delta puts the source's own values over it."""
    return there.get(MIGRATED_FROM) == copied[MIGRATED_FROM] and MIGRATED_AT in there


def same_or_ours(there: Mapping[str, Any], copied: Mapping[str, Any]) -> bool:
    """Whether the item at default's key may stand for ``copied``: equal to it, or the migration's own earlier copy
    of the same source item (what ``copy_page`` counts ``already`` or ``changed``, never a stop)."""
    return canonical(there) == canonical(copied) or _ours(there, copied)


@dataclass(frozen=True)
class Registered:
    """What one page registered before its rows: the rows put new, and the ones already there."""

    put: int = 0
    already: int = 0


#: A registry row's put if absent (False: its key already holds a row) and the read of the row its key holds.
PutNew = Callable[[Mapping[str, Any]], bool]
Existing = Callable[[Mapping[str, Any]], Mapping[str, Any] | None]
#: A deployment row made into its copy in default, as the Scan makes it.
CopyOf = Callable[[Mapping[str, Any]], Mapping[str, Any]]


def register_rows(copies: Iterable[Mapping[str, Any]], *, put_new: PutNew, existing: Existing,
                  refused: Callable[[], Exception]) -> Registered:
    """Rows a page needs in default before its own (a link's registry row, an item's row), each put only if absent;
    one already there counts when it is equal or the migration's own earlier copy (``same_or_ours``), and anything
    else raises ``refused()`` (a key taken and gone again too), never overwritten."""
    put = already = 0
    for copy in copies:
        if put_new(copy):
            put += 1
            continue
        there = existing(copy)
        if there is None or not same_or_ours(there, copy):
            raise refused()
        already += 1
    return Registered(put, already)


def rows_by_id(rows: Iterable[Mapping[str, Any]], id_of: Callable[[str], str | None],
               valid: Callable[[str], bool], refused: Callable[[], Exception]) -> dict[str, Mapping[str, Any]]:
    """A registry partition's rows as one page reads them, by the id each one's sort key names (``id_of``: None for a
    row that is no entry, left out); ``refused()`` raised for an id ``valid`` does not accept."""
    found: dict[str, Mapping[str, Any]] = {}
    for row in rows:
        row_id = id_of(str(row.get('sk', '')))
        if row_id is None:
            continue
        if not valid(row_id):
            raise refused()
        found[row_id] = row
    return found


#: A family's own rewrite of an item after ``copied_item`` (the design's per-family rules: a settings kind's fields,
#: later an object key): the copy as default holds it, what the compare and the digest read. ItemRefused for an item
#: the family cannot copy as it is.
Transform = Callable[[dict[str, Any]], dict[str, Any]]


class ItemRefused(ValueError):
    """An item a family's transform cannot copy as it is (``reason``, a fixed code): the step stops, named."""

    def __init__(self, family: str, reason: str) -> None:
        super().__init__(f'an item of the family {family} cannot be copied: {reason}')
        self.family, self.reason = family, reason


class FamilyRefused(ItemRefused):
    """A family's ItemRefused, given its ``reason`` only: its rules module subclasses it, naming the family in
    ``of``, and migrate_copy.py ``REFUSALS`` names the subclass, so the step stops on it by name even when the rules
    module and the engine were loaded apart. ``row``: the deployment row the operator must look at (its table keys),
    for a refusal whose fix is that row's removal (migrate_copy.py's report names it as ``row``; never a run record)."""

    of: ClassVar[str] = ''

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        if not cls.of:
            raise TypeError(f'{cls.__qualname__} names no family (of)')

    def __init__(self, reason: str, row: Mapping[str, str] | None = None) -> None:
        super().__init__(type(self).of, reason)
        self.row = dict(row) if row is not None else None


def _unchanged(item: dict[str, Any]) -> dict[str, Any]:
    return item


#: Put ``copied`` over ``there``, the migration's own earlier copy at the same key, only if that copy is still the
#: one read (its ``migrated_at`` and ``migrated_from`` unchanged): True when put, False when the condition failed.
Replace = Callable[[Mapping[str, Any], Mapping[str, Any]], bool]


def copy_page(items: Iterable[Mapping[str, Any]], table: str, family: str, ws: str, at: str, key: bytes,
              counts: Counts, *, put_new: Callable[[Mapping[str, Any]], bool],
              existing: Callable[[Mapping[str, Any]], Mapping[str, Any] | None],
              transform: Transform = _unchanged, replace: Replace | None = None) -> None:
    """Copy one page's items of ``family`` into default (``put_new``: a put only if the key is new, False when it is
    taken; ``existing``: the item at default's key, read strongly consistent; ``transform``: the family's own rewrite,
    applied after the keys'). FamilyDiffers when a taken key holds anything but an equal item or the migration's own
    earlier copy. The counts and digests are added to ``counts``.

    ``replace``, M3's delta pass only (docs/multi-workspace.md, the cut-over's step 2): the migration's own earlier
    copy of a source item changed since is put again over itself (``recopied``, its new copy digested), only while it
    is still the copy read; a copy changed since the read stops the family (FamilyDiffers). Without it (M2) such a
    copy is ``changed``, left as it is."""
    for item in items:
        counts.read += 1
        copied = transform(copied_item(item, table, family, ws, at))
        if counts.mark is not None and copied.get(counts.mark[0]) is True:
            counts.marked += 1
        if put_new(copied):
            counts.copied += 1
            counts.digests.append(keyed_digest(key, canonical(copied)))
            continue
        there = existing(copied)
        if there is None:
            raise FamilyDiffers(family)
        held = there  # what default holds after this item: the digest is always of it
        if canonical(there) == canonical(copied):
            counts.already += 1
        elif not _ours(there, copied):
            raise FamilyDiffers(family)
        elif replace is None:
            counts.changed += 1  # the source changed after an earlier run copied it: M3's delta copies it again
        elif replace(copied, there):
            counts.recopied += 1
            held = copied
        else:
            raise FamilyDiffers(family)  # the copy changed between its read and the put: never overwritten blind
        counts.digests.append(keyed_digest(key, canonical(held)))


Listing = Callable[[Mapping[str, Any], str, str], 'dict[str, Any] | None']


def _listing_row(key: Mapping[str, str], item: Mapping[str, Any], at: str) -> dict[str, Any]:
    """The store's own listing key, with the migration's two marks: ``MIGRATED_AT`` (no stream consumer wakes) and
    ``migrated_from`` naming the source partition (the cleanup's "whose item it is": the migration's own row)."""
    return {**key, MIGRATED_FROM: {'pk': str(item['pk'])}, MIGRATED_AT: at}


def _objectives_listing(item: Mapping[str, Any], ws: str, at: str) -> dict[str, Any] | None:
    """A person's objectives (``USERCTX#{sub}`` / ``config``) are listed in ``WS#{d}#USERCTX_SUBS`` / ``{sub}``, the
    key shared/company_context.py ``put_my_context`` writes (shared/ws_repo.py ``user_context_owners_pk``)."""
    sub = str(item['pk']).removeprefix('USERCTX#')
    return _listing_row({'pk': user_context_owners_pk(WorkspaceScope(ws)), 'sk': sub}, item, at)


def watermark_parts(source: str) -> tuple[str, str] | None:
    """A deployment watermark's ``source`` (``{plugin}#{key}``, plugins/_shared/base_ingestor.py
    ``_watermark_source``) as ``(plugin, key)``, split at its first ``#``; None when it names no plugin or no key."""
    plugin, _, key = source.partition('#')
    return (plugin, key) if plugin and key else None


def _watermarks_listing(item: Mapping[str, Any], ws: str, at: str) -> dict[str, Any] | None:
    """A watermark is listed in voc-aggregates' ``WS#{d}#WATERMARK_KEYS`` / ``{plugin}#{key}``, the row
    base_ingestor.py ``set_watermark`` puts before it (shared/ws_repo.py ``watermark_directory_key``). None for a
    ``source`` naming no plugin, which the family's transform refuses before anything is written. Its
    ``migrated_from`` names the source watermark by its one key, ``source``."""
    parts = watermark_parts(str(item['source']))
    if parts is None:
        return None
    key = watermark_directory_key(WorkspaceScope(ws), *parts)
    return {**key, MIGRATED_FROM: {'source': str(item['source'])}, MIGRATED_AT: at}


#: An email intake dedupe row whose ``ttl`` is not a number: its directory row's expiry cannot be the worker's.
INTAKE_TTL_NOT_A_NUMBER: Final = 'email_intake_ttl_not_a_number'


def _email_intake_listing(item: Mapping[str, Any], ws: str, at: str) -> dict[str, Any] | None:
    """An email intake dedupe row is listed as E2's worker lists it (lambda/email_intake/state.py ``_listed``,
    shared/email_intake_keys.py ``directory_key``): a sender's counter row in the senders' own listing
    (``WS#{d}#EMAIL_SENDER_KEYS``, 8.00.00), every other row as a watermark is (``WS#{d}#WATERMARK_KEYS`` /
    ``email_intake#…``); its directory row expires ``DIRECTORY_MARGIN`` after the row, as the worker writes it, so the
    directory never outgrows the rows that can still exist. A row with no ttl lists one with none;
    one whose ttl is not a number (DynamoDB's TTL reads numbers only) refuses the step, named, nothing written.
    M3's delta must refresh this ttl when a row's grows after the copy (a thread bumped), or the directory row expires
    first and default's hard delete no longer finds that copy: the put here is put-if-new, never a rewrite."""
    listing = _watermarks_listing(item, ws, at)
    ttl = item.get('ttl')
    if listing is not None:
        tail = str(item['source']).removeprefix(f'{EMAIL_INTAKE_SOURCE}#')
        listing = {**listing, **intake_directory_key(WorkspaceScope(ws), tail)}
    if listing is None or ttl is None:
        return listing
    if isinstance(ttl, bool) or not isinstance(ttl, (int, Decimal)):
        raise ItemRefused('email_intake', INTAKE_TTL_NOT_A_NUMBER)
    return {**listing, 'ttl': int(ttl) + int(INTAKE_DIRECTORY_MARGIN.total_seconds())}


def listing_of(table: str, family: str, item: Mapping[str, Any], ws: str) -> dict[str, Any] | None:
    """The listing row ``item`` (a source item) gets, without the migration's marks' times; None when none."""
    listing = LISTINGS.get((table, family))
    return listing(item, ws, '') if listing is not None else None


def _participants_listing(item: Mapping[str, Any], ws: str, at: str) -> dict[str, Any] | None:
    """A list's, a person's or an address guard's partition is listed in ``WS#{d}#PARTICIPANTS``, the key
    shared/participants_keys.py ``participants_index_key`` gives for its partition in default; the ``LISTS`` /
    ``PEOPLE`` rows, which that index does not name (its ValueError), list nothing."""
    scope = WorkspaceScope(ws)
    try:
        key = participants_index_key(scope.prefix + str(item['pk']), workspace=scope)
    except ValueError:
        return None
    return _listing_row(key, item, at)


def _conversants_listing(item: Mapping[str, Any], ws: str, at: str) -> dict[str, Any] | None:
    """A person's conversations (``USER#{sub}``) are listed in ``WS#{d}#CONVERSANTS`` / ``{sub}`` with ``first_at``, the
    row shared/conversations.py ``record_conversant`` writes (``conversant_key``): ``first_at`` is when they were kept in
    default, the copy's time. ``USER#`` with no sub lists nothing."""
    sub = str(item['pk']).removeprefix(USER_PARTITION_PREFIX)
    if not sub:
        return None
    return {**_listing_row(conversant_key(WorkspaceScope(ws), sub), item, at), CONVERSANT_FIRST_AT: at}


#: The Radar partitions each brand has (a release timeline, a brand's scan state; its reviews' months, daily
#: counters and dedupe markers, the ``radar_reviews`` family's), which a workspace's owner list names
#: (shared/radar_keys.py ``owned_row``, shared/radar_store.py ``_name_partitions``); the scan's and the settings'
#: partitions are fixed, swept whole.
RADAR_BRAND_HEADS: Final = ('RELEASE#', 'RADARSCAN#', 'RADAR#', 'RADARID#')


def _radar_listing(item: Mapping[str, Any], ws: str, at: str) -> dict[str, Any] | None:
    """A brand's Radar partition (``RELEASE#{brand}``, ``RADARSCAN#{brand}``, its reviews' ``RADAR#{brand}…`` and
    ``RADARID#{brand}``: ``RADAR_BRAND_HEADS``) is listed in default's owner list,
    ``WS#{d}#RADAR_OWNED`` / ``WS#{d}#{partition}``, the row the scan puts before it writes in one (shared/radar_keys.py
    ``owned_row``), which default's hard delete reads (jobs/workspace_delete/sweeps.py ``_radar_partitions``); the
    fixed partitions (``RADARSCAN``, ``SETTINGS#radar``) list nothing: the delete sweeps them whole."""
    pk = str(item['pk'])
    if not pk.startswith(RADAR_BRAND_HEADS):
        return None
    scope = WorkspaceScope(ws)
    return _listing_row(owned_row(scope, scope.prefix + pk), item, at)


#: An agent's and a workflow's partition heads in voc-agents, each with its id's shape and the registry row's id field
#: (shared/agents_store.py ``_registry_entry``).
AGENT_REGISTRY_HEADS: Final = (('AGENT#', AGENT_ID_RE, 'agent_id'), ('WORKFLOW#', WORKFLOW_ID_RE, 'workflow_id'))


def _agents_listing(item: Mapping[str, Any], ws: str, at: str) -> dict[str, Any] | None:
    """An agent's or a workflow's partition is registered in default's ``WS#{d}#AGENT_REGISTRY`` / ``AGENT#{id}`` or
    ``WORKFLOW#{id}`` with its id and ``created_at``, the row agents_store.py puts with its first row and default's
    hard delete and export read (``created_at`` the copy's time, when default came to hold it). An id not shaped like
    one lists nothing: the family's rule refuses it before anything is written."""
    pk = str(item['pk'])
    for head, shape, id_field in AGENT_REGISTRY_HEADS:
        row_id = pk.removeprefix(head)
        if pk.startswith(head) and shape.fullmatch(row_id):
            key = {'pk': agent_registry_pk(WorkspaceScope(ws)), 'sk': pk}
            return {**_listing_row(key, item, at), id_field: row_id, 'created_at': at}
    return None


#: A run's journal partition head in voc-agents (shared/agents_store.py ``_events_partition``).
RUN_JOURNAL_HEAD: Final = 'RUN#'


def _runs_listing(item: Mapping[str, Any], ws: str, at: str) -> dict[str, Any] | None:
    """An agent run's partitions in default's ``WS#{d}#AGENT_REGISTRY`` (3g3-r1): its journal ``RUN#{run}`` as
    ``RUN#{run}`` with its ``run_id`` and ``created_at``, the row default's hard delete builds the journal's partition
    from (jobs/workspace_delete/sweeps.py ``_AGENT_REGISTRY_KINDS``); a run's own row, in its agent's partition, as
    that agent's (``_agents_listing``: put only if new, so the ``agents`` step's and this one's are one row). An id not
    shaped like one lists nothing: the family's rule refuses it before anything is written."""
    pk = str(item['pk'])
    run_id = pk.removeprefix(RUN_JOURNAL_HEAD)
    if pk.startswith(RUN_JOURNAL_HEAD) and RUN_ID_RE.fullmatch(run_id):
        key = {'pk': agent_registry_pk(WorkspaceScope(ws)), 'sk': pk}
        return {**_listing_row(key, item, at), 'run_id': run_id, 'created_at': at}
    return _agents_listing(item, ws, at)


def _engineering_settings_listing(item: Mapping[str, Any], ws: str, at: str) -> dict[str, Any] | None:
    """(8.00.00) Each engineering settings partition the family copies (``SETTINGS#engineering`` and, since stream A4,
    ``SETTINGS#engineering_setup``) is registered in default's ``WS#{d}#AGENT_REGISTRY`` / ``ENGINEERING#<which>``
    with ``created_at``, the row a save in a workspace writes in its transaction (shared/engineering_settings_rows.py
    ``registry_entry``) and default's hard delete and export read (jobs/workspace_delete/sweeps.py
    ``_AGENT_REGISTRY_KINDS``); one row a partition, whichever of its settings comes first. Any other partition lists
    nothing (the family's forms name no other)."""
    for which in (ENGINEERING_SETTINGS, ENGINEERING_SETUP):
        if item['pk'] == setting_partition(which, None):
            key = {'pk': agent_registry_pk(WorkspaceScope(ws)), 'sk': f'{ENGINEERING_REGISTRY_PREFIX}{which}'}
            return {**_listing_row(key, item, at), 'created_at': at}
    return None


#: A family's listing row for each item's partition (the stores' own indexes, which default's hard delete reads:
#: jobs/workspace_delete/sweeps.py). The source item, default's id and ``at`` give the row, or None.
LISTINGS: Final[Mapping[tuple[str, str], Listing]] = {('voc-aggregates', 'user_contexts'): _objectives_listing,
                                                      ('voc-participants', 'participants'): _participants_listing,
                                                      # an ask's partition and a mirror's person partition (7.482.00)
                                                      ('voc-participants', 'participant_asks'): _participants_listing,
                                                      ('voc-watermarks', 'watermarks'): _watermarks_listing,
                                                      ('voc-watermarks', 'email_intake'): _email_intake_listing,
                                                      ('voc-conversations', 'conversations'): _conversants_listing,
                                                      ('voc-radar', 'radar'): _radar_listing,
                                                      ('voc-radar', 'radar_reviews'): _radar_listing,
                                                      ('voc-agents', 'agents'): _agents_listing,
                                                      ('voc-agents', 'agent_runs'): _runs_listing,
                                                      ('voc-agents', 'engineering_settings'): _engineering_settings_listing}
#: By table and family: a family name may have forms in more than one table (``projects``: voc-projects and a
#: project's links in voc-participants), and a listing goes into its own store's table, the walked one unless named
#: here (``listing_table``): the watermarks' directory is in voc-aggregates.
LISTING_FAMILIES: Final = frozenset(family for _table, family in LISTINGS)
LISTING_TABLES: Final[Mapping[tuple[str, str], str]] = {('voc-watermarks', 'watermarks'): 'voc-aggregates',
                                                         ('voc-watermarks', 'email_intake'): 'voc-aggregates'}
#: The families whose rows' registry rows the step puts in default before each page (migration_projects.py
#: ``register_page``, migration_links.py ``register_links``), counted as listings are (``listed``, ``listed_already``).
REGISTERED_FAMILIES: Final = frozenset({'projects', 'docshares', 'library'})


def listing_table(table: str, family: str) -> str:
    """The table ``family``'s listing rows go into (the walked ``table`` unless ``LISTING_TABLES`` names another)."""
    return LISTING_TABLES.get((table, family), table)


def list_page(items: Iterable[Mapping[str, Any]], table: str, family: str, ws: str, at: str, counts: Counts, *,
              put_new: Callable[[Mapping[str, Any]], bool]) -> None:
    """The page's listing rows of ``family`` (``LISTINGS``), one per partition, each put only if new: before the
    page's items, as the stores list a partition before they write in it, so a run that stops between the two leaves
    a listed partition with nothing in it, never a copied row default's hard delete cannot find. A taken key is
    counted (``listed_already``), never compared nor overwritten: the store's own row, an earlier run's, or this
    run's from an earlier page (a partition the Scan returns over two pages is listed once and counted twice), so
    ``listed`` is the rows this run wrote and ``listed + listed_already`` no count of partitions."""
    listing = LISTINGS.get((table, family))
    if listing is None:
        return
    rows = {}
    for item in items:
        row = listing(item, ws, at)
        if row is not None:
            rows.setdefault((row['pk'], row['sk']), row)
    for row in rows.values():
        if put_new(row):
            counts.listed += 1
        else:
            counts.listed_already += 1


#: The families whose copies carry a mark the step's report counts: the agents' turned off on the way
#: (migration_agents.py ``MIGRATION_ENABLED``), counted as ``agents_disabled`` for the runbook to say how many 3g3-r
#: turns back on.
COUNTED_MARKS: Final[Mapping[str, tuple[str, str]]] = {'agents': ('migration_enabled', 'agents_disabled')}


def checkpoint_key(ws: str, table: str, step: str) -> dict[str, str]:
    return {'pk': f'WS#{ws}', 'sk': f'{CHECKPOINT_PREFIX}{table}#{step}'}


#: M3's delta pass's own checkpoint and digest records, beside M2's: ``MIGRATION#{table}#{step}#delta#{pass}``.
DELTA_MARK: Final = '#delta#'
#: A delta pass's name (the cut-over's freeze it runs under): one plain token, never a key separator.
_PASS_NAME: Final = re.compile(r'[A-Za-z0-9_.:+-]{1,128}')


def walk_step(step: str, delta: str) -> str:
    """The name a step's checkpoint and digest records are keyed on: the step's own (M2, ``delta`` empty), or in
    M3's delta pass the step's with ``DELTA_MARK`` and the pass's name, the freeze it runs under. So each freeze's
    delta walks every family again from its first page (a done walk is never walked again: M2's, or an earlier
    freeze's delta), a rerun under the same freeze resumes its own, and every pass's records are its own. ValueError
    for a step already marked or a pass name that is not one plain token."""
    if '#delta' in step:
        raise ValueError('a step name never holds the delta pass mark')
    if not delta:
        return step
    if not _PASS_NAME.fullmatch(delta):
        raise ValueError("a delta pass's name is one plain token")
    return f'{step}{DELTA_MARK}{delta}'


def checkpoint_row(ws: str, table: str, step: str, families: Mapping[str, Counts], cursor: Mapping[str, Any] | None,
                   *, pages: int, release: str, at: str) -> dict[str, Any]:
    """The step's checkpoint: each family's counts, the pages walked, the Scan's next start (absent once the walk
    ended: then ``done``), the release, when. No operator: who ran it is in the deployment's run record
    (``MIGRATION#runs``), never on default's rows. Secret (the cursor holds item keys)."""
    return {**checkpoint_key(ws, table, step), 'families': {name: counts.as_row() for name, counts in families.items()},
            'pages': pages, 'release': release, 'at': at, 'done': cursor is None,
            **({'cursor': dict(cursor)} if cursor else {})}


@dataclass
class Resumed:
    """A checkpoint read back: each family's counts so far, the cursor to resume from, the pages walked, done."""

    families: dict[str, Counts]
    cursor: dict[str, Any] | None
    pages: int
    done: bool


def resumed(row: Mapping[str, Any] | None, names: Sequence[str], *,
            objects: frozenset[str] = frozenset(), delta: bool = False) -> Resumed:
    """``row`` (or none) as the walk resumes it; every count an int (DynamoDB answers numbers as Decimal).
    ``objects``: the step's families whose rows name objects it copies (their object counts kept); ``delta``: M3's
    delta pass (``recopied`` kept)."""
    found = (row or {}).get('families') or {}

    def counted(name: str, field_name: str) -> int:
        return int((found.get(name) or {}).get(field_name, 0))

    families = {name: Counts(read=counted(name, 'read'), copied=counted(name, 'copied'),
                             already=counted(name, 'already'), changed=counted(name, 'changed'),
                             lists=name in LISTING_FAMILIES | REGISTERED_FAMILIES, listed=counted(name, 'listed'),
                             listed_already=counted(name, 'listed_already'), objects=name in objects,
                             objects_copied=counted(name, 'objects_copied'),
                             objects_already=counted(name, 'objects_already'),
                             objects_changed=counted(name, 'objects_changed'),
                             objects_missing=counted(name, 'objects_missing'),
                             objects_removed=counted(name, 'objects_removed'), mark=COUNTED_MARKS.get(name),
                             marked=counted(name, COUNTED_MARKS[name][1]) if name in COUNTED_MARKS else 0,
                             delta=delta, recopied=counted(name, 'recopied'),
                             objects_recopied=counted(name, 'objects_recopied'))
                for name in names}
    cursor = (row or {}).get('cursor')
    return Resumed(families, dict(cursor) if cursor else None, int((row or {}).get('pages', 0)),
                   bool((row or {}).get('done')))


def digest_records(ws: str, table: str, step: str, page: int, families: Mapping[str, Counts]) -> list[dict[str, Any]]:
    """A page's digest records, one per family of the step, an empty one too (``count`` 0): a page redone after its
    rows of a family went overwrites that family's earlier record rather than leaving it.
    ``MIGRATION#{table}#{step}#digests#{page}#{family}``, the digests packed as bytes (``DIGEST_BYTES`` each, in order)
    and counted. A family whose rows name objects (``Counts.objects``) counts its page's object digests and missing
    objects' there too (``object_count``, ``missing_count``) and keeps them in part records of their own
    (``…#{family}#objects#{part}``, ``…#missing#{part}``, ``OBJECT_PART`` digests each at most, so each stays under
    DynamoDB's 400 KB item however many objects a page's rows name), their number in ``object_parts`` and
    ``missing_parts``: a reader reads those parts only (a page redone with fewer leaves its earlier last part behind,
    never read). ValueError for a digest of another length: packed, it would shift every digest after it."""
    base = checkpoint_key(ws, table, step)
    records: list[dict[str, Any]] = []
    for name, counts in families.items():
        sk = f"{base['sk']}#digests#{page:06}#{name}"
        record: dict[str, Any] = {'pk': base['pk'], 'sk': sk, 'family': name, 'count': len(counts.digests),
                                  'digests': _packed(counts.digests)}
        parts: list[dict[str, Any]] = []
        if counts.objects:
            for kind, label, digests in (('objects', 'object', counts.object_digests),
                                         ('missing', 'missing', counts.missing_digests)):
                chunks = [digests[start:start + OBJECT_PART] for start in range(0, len(digests), OBJECT_PART)]
                record[f'{label}_count'], record[f'{label}_parts'] = len(digests), len(chunks)
                parts += [{'pk': base['pk'], 'sk': f'{sk}#{kind}#{index:03}', 'family': name, 'kind': kind,
                           'count': len(chunk), 'digests': _packed(chunk)} for index, chunk in enumerate(chunks)]
        records += [record, *parts]
    return records


def _packed(digests: Sequence[str]) -> bytes:
    return b''.join(_digest_bytes(digest) for digest in digests)


def _digest_bytes(digest: str) -> bytes:
    raw = bytes.fromhex(digest)
    if len(raw) != DIGEST_BYTES:
        raise ValueError('a digest record holds HMAC-SHA-256 digests only')
    return raw
