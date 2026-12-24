"""3h-M3, the verify's read-back of default's rows (7.603.00; docs/multi-workspace.md "The cut-over mark", step 3;
migrate_cutover.py ``run_step``'s ``verify``): what default holds, read back under the freeze, against what M3's delta
pass recorded it put there.

The delta pass (migrate_cutover.py ``delta_steps``) walks every copy step's table again under the freeze and records,
page by page, the keyed digest of the item default holds after it for every source item it walked
(migration_copy.py ``copy_page`` and ``digest_records``: ``MIGRATION#{table}#{step}#delta#{pass}#digests#…``), and
``delta-gone`` then deletes the copies whose source is gone. So, with the deployment's writes frozen, default's
copies of a family are exactly those digests: the same multiset, no more, no fewer.

``verify_rows`` reads each copy step's records (its own delta checkpoint ``done``, else ``delta_not_done``), walks
default's items of each copy table (strongly consistent pages, ``Store.scan_default``), places each copy in its family
by its source's keys (``migrate_copy.gone_family``: the walk's own rule; an item the migration did not copy, a listing
row, is not one), digests it as the copy step did (``keyed_digest(canonical(item))``, the migration's two attributes
left out), and compares the two multisets per (table, family), as one signed tally of 32-byte digests per table
(each recorded one adds, each held one takes away: memory bounded by a table's copies, once). Any difference refuses
``rows_differ``, each named by table and family with how many are missing (recorded, not held) and extra (held, not
recorded): never a key or a value. The hold is renewed on every page (``lock_lost``). It runs only in a delta pass
(``Store.delta``; outside one ``delta_only``: M2's own records predate the freeze).

**An expired copy is not judged:** a copy whose ``ttl`` has passed (``migrate_copy.ttl_passed``, as delta-gone judges
it) is DynamoDB's sweep's to remove whenever it comes, so one held is left out of both sides (its digest taken off the
recorded side too, as often as held). A recorded copy the sweep removed between the delta and the verify, or that
delta-gone deleted as expired while its source still waits for its own sweep, reads missing: the run refuses
``rows_differ`` (and lifts its freeze, as any stop before the mark does). A later run is a new delta pass, which no
longer records a source the sweep has removed: it verifies once DynamoDB's sweep has removed the source too (usually
within two days), never passing on a guess. A deployment with no migration key for default refuses ``no_migration_key``
(M2 made it with its first copy).

**The projects** (``verify_projects``, the design's step 3 for P1): default's project registry
(``WS#{d}#PROJECT_IDS``) holds exactly the deployment's ids (``PROJECT_IDS``, both read whole, strongly consistent);
each id's claim (``PROJECT_ID#{id}`` / ``CLAIM``) names default; and no claim names default for an id outside it
(voc-projects' claims walked, strongly consistent, the hold renewed on every page). Any difference refuses
``projects_differ`` with how many ids are missing, extra, unclaimed and claimed outside: never an id.

**The members** (``verify_members``, precondition (f)): default's members (its ``MEMBER#`` rows, read a page at a
time strongly consistent, the hold renewed before each) are exactly the deployment's groups' members to be
(``Store.members``, the operator's Cognito reads M2's members step makes: an account in both groups once, as an admin),
each with the role its groups give. The delta's members step settles default to the groups first (ruling B: a member
no group lists removed, a role the groups changed set), so a member missing from default, one more in it or a role
that differs means that settling did not hold: it refuses ``members_differ``, by count, never a sub or an address. The
accounts in neither group (an account a workspace's invite made) are counted as a note (``accounts_in_neither_group``,
the operator's Cognito read), never a refusal.

**The one-record steps** (``verify_settings``): each of the plugins, design-tools and radar-exa steps' records of this
delta pass is done (else ``delta_not_done``, naming the step), and default holds what it says the pass put there, digested
as the step digests it: each plugin's settings (``default_plugin_values``) the record's ``digests``' digest, and every
other plugin of the checkout (``known_plugins``) or that any record of the step names (M2's or a delta pass's: what
it put or cleared) holding none, a record naming no plugin id refused ``plugin_record_stray``; the design
tools' tokens the record's ``digest``; the Exa key, as ``{'api_key': key or ''}``, the record's ``digest`` (none on
both sides digests alike). A value default's readers refuse (``MalformedCredentials``) differs, and a done record
without its digests is not done. Any difference refuses ``settings_differ``, naming the plugin ids and the
credential families, never a value. The plugins' enable rows (``PLUGIN#{p}``, outside default's control partition) are
not read back: the pass's apply put each before its done record, and only an admin's route in an ``active`` workspace
changes one.

**The copies whose source is gone** (``verify_objects_gone``; voc-lead's ruling of 12-15, a trust bug: D5): each prefix
walk whose bucket the deployment has (``walk_bucket``) has its delta-gone object half of this pass done (else ``delta_not_done``,
naming the family), and none of its copies' sources gone (migration_objects_gone.py): one that stands refuses
``objects_gone``, by family with its count and the first keys its records name (``GONE_NAMED``), never content.
Nothing deletes them here: the owner decides each one. A processed copy the expiry runner is due to delete is a note
(``objects_expired``).

**The objects' bytes** are read back by migration_readback.py (``verify_objects``), beside this module, against the
same delta records (``recorded``, ``tally_differences``). The MCP tokens are moved in place at step 5,
after the mark: step 7's last check judges them.
"""
from __future__ import annotations

import sys
from collections import Counter, defaultdict
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parent))   # this folder

import migrate_copy as m2  # this folder: M2's steps, their store and the delta's walk names
import migration_routes as routes  # this folder: the packed digests' reader
from botocore.exceptions import BotoCoreError, ClientError

from shared.workspace_credentials import MalformedCredentials
from shared.workspace_ids import WORKSPACE_FIELD
from shared.workspace_members import MEMBER_PREFIX  # a member row's sort key in default's control partition
from shared.ws_repo import PROJECT_CLAIM_PREFIX, PROJECT_CLAIM_SORT_KEY

copier = m2.copier

READY: Final = 'ready'
REFUSED: Final = 'refused'
DELTA_ONLY: Final = m2.DELTA_ONLY
ROWS_DIFFER: Final = 'rows_differ'
DELTA_NOT_DONE: Final = 'delta_not_done'
LOCK_LOST: Final = 'lock_lost'
NO_MIGRATION_KEY: Final = 'no_migration_key'
PROJECTS_DIFFER: Final = 'projects_differ'
MEMBERS_DIFFER: Final = 'members_differ'
SETTINGS_DIFFER: Final = 'settings_differ'
#: A copy in default whose source is gone from the deployment (delta-gone's object half named it): M3 stops.
OBJECTS_GONE: Final = 'objects_gone'
#: A plugins record naming no plugin id, or a name field that is no mapping: a hand edit, never read as a path.
PLUGIN_RECORD_STRAY: Final = 'plugin_record_stray'
#: voc-projects, the deployment's project registry (default's under its prefix) and a project's claim: their owners'.
PROJECTS_TABLE: Final = m2.PROJECTS_TABLE
PROJECT_REGISTRY_PK: Final = m2.project_rules.PROJECT_REGISTRY_PK
CLAIM_PREFIX: Final = PROJECT_CLAIM_PREFIX
CLAIM_SK: Final = PROJECT_CLAIM_SORT_KEY


class LockLost(RuntimeError):
    """The run's hold was lost between two pages."""


Tally = Counter[tuple[str, bytes]]


#: A part of a check over the held store: (the store, default's id, the hold's renewal) to its answer.
Part = Callable[[m2.Store, str, Callable[[], bool]], Mapping[str, Any]]


def part_answer(part: Part, held_store: m2.Store, default: str, renew: Callable[[], bool], *, field: str,
                name: str) -> Mapping[str, Any]:
    """``part``'s answer on the held store; an AWS error is the run's own (exit 2): an error answer naming the part
    (``{field: name}``)."""
    try:
        return part(held_store, default, renew)
    except (ClientError, BotoCoreError) as error:
        return {'status': m2.m1.ERROR, 'error_code': str(m2.m1.s0.error_code(error)), field: name}


def item_digest(digest_key: bytes, item: Mapping[str, Any]) -> bytes:
    """An item's digest as the copy step recorded it (``keyed_digest(canonical(item))``)."""
    return bytes.fromhex(copier.keyed_digest(digest_key, copier.canonical(item)))


def recorded(store: m2.Store, ws: str, table: str, step: str, tally: Tally, renew: Callable[[], bool]) -> bool:
    """A copy step's delta records for default added to ``tally`` a Query page at a time (the hold renewed before
    each page is asked for, and once more before the answer that there is none), each (family, digest) once per record
    of it: False (nothing added) when the step's delta walk is not done (its checkpoint, the pass's own)."""
    walk = copier.walk_step(step, store.delta)
    key = copier.checkpoint_key(ws, table, walk)
    checkpoint = store.checkpoint(key)
    if not checkpoint or not checkpoint.get('done'):
        return False
    pages = iter(store.records(ws, f"{key['sk']}#digests#"))
    while True:
        if not renew():   # before each page is fetched (the Query runs as the next page is asked for)
            raise LockLost
        page = next(pages, None)
        if page is None:
            return True
        for row in page:
            if 'kind' in row:   # a row-object family's object or missing parts: the objects' own
                continue
            family = str(row['family'])
            for digest in routes.unpacked_digests(row):
                tally[(family, bytes.fromhex(digest))] += 1


def held(store: m2.Store, ws: str, table: str, digest_key: bytes, renew: Callable[[], bool], tally: Tally,
         at: str) -> int:
    """Default's copies in ``table`` taken off ``tally``, each (family, digest) once per copy held, every page strongly
    consistent, the hold renewed before each; a copy whose ``ttl`` has passed by ``at`` left out of both sides (the
    module docstring). The copies judged."""
    judged = 0
    cursor: Mapping[str, Any] | None = None
    while True:
        if not renew():
            raise LockLost
        items, cursor = store.scan_default(table, ws, cursor)
        for item in items:
            family = m2.gone_family(table, item)
            if family is None:
                continue
            entry = (family, item_digest(digest_key, item))
            if m2.ttl_passed(item, at):
                if tally[entry] > 0:   # recorded: taken off that side too
                    tally[entry] -= 1
                continue
            tally[entry] -= 1
            judged += 1
        if cursor is None:
            return judged


def delta_rows_opening(store: m2.Store,
                       ws: str) -> tuple[dict[str, Any] | None, bytes, dict[str, m2.copier.Transform]]:
    """The opening of a rows pass over the delta for default ``ws`` (the last check's, the rollback's compare): its
    refusal (no delta pass: ``DELTA_ONLY``; no migration key: ``NO_MIGRATION_KEY``), else None with the migration's
    digest key and each family's copy rule as a dry run applies it (``m2.copy_transforms``). With a refusal the other
    two are empty, and its callers return the refusal at once."""
    refused, digest_key = delta_key(store, ws)
    if refused is not None:
        return refused, b'', {}
    return None, digest_key, m2.copy_transforms(store, ws)


def delta_key(store: m2.Store, ws: str) -> tuple[dict[str, Any] | None, bytes]:
    """The migration's digest key for default ``ws`` in a delta pass, or the refusal (no delta pass: ``DELTA_ONLY``;
    no migration key: ``NO_MIGRATION_KEY``) with an empty key."""
    if not store.delta:
        return {'status': REFUSED, 'reason': DELTA_ONLY}, b''
    digest_key = store.migration_key(ws, False)
    if not digest_key:
        return {'status': REFUSED, 'reason': NO_MIGRATION_KEY}, b''
    return None, digest_key


def undone_step(store: m2.Store, ws: str, table: str, names: Sequence[str], tally: Counter[Any],
                renew: Callable[[], bool]) -> dict[str, Any] | None:
    """The refusal for the first of ``table``'s steps ``names`` whose delta walk is not done (``recorded``, which
    tallies each done one's records), else None."""
    for step in names:
        if not recorded(store, ws, table, step, tally, renew):
            return {'status': REFUSED, 'reason': DELTA_NOT_DONE, 'table': table, 'step': step}
    return None


def table_steps(store: m2.Store,
                steps: Mapping[str, tuple[str, tuple[str, ...]]]) -> list[tuple[str, list[str], list[str]]]:
    """``steps_by_table``'s tables in order, each with its steps and their families."""
    return [(table, names, [family for step in names for family in steps[step][1]])
            for table, names in steps_by_table(store, steps).items()]


def steps_by_table(store: m2.Store, steps: Mapping[str, tuple[str, tuple[str, ...]]]) -> dict[str, list[str]]:
    by_table: dict[str, list[str]] = defaultdict(list)
    for step, (table, _families) in steps.items():
        if store.has_table(table):
            by_table[table].append(step)
    return dict(sorted(by_table.items()))


def tally_differences(table: str, tally: Tally) -> list[dict[str, Any]]:
    """The tally's leftovers by family: a positive count recorded and not held (missing), a negative held and not
    recorded (extra)."""
    missing: Counter[str] = Counter()
    extra: Counter[str] = Counter()
    for (family, _digest), count in tally.items():
        if count > 0:
            missing[family] += count
        elif count < 0:
            extra[family] -= count
    return [{'table': table, 'family': family, 'missing': missing[family], 'extra': extra[family]}
            for family in sorted(set(missing) | set(extra))]


def verify_rows(store: m2.Store, ws: str, renew: Callable[[], bool], *, at: str,
                steps: Mapping[str, tuple[str, tuple[str, ...]]] = m2.COPY_STEPS) -> dict[str, Any]:
    """The module docstring's read-back for default ``ws``, in the delta pass ``store.delta``, over ``steps`` (every
    copy step; a deployment's table it may leave out skipped, ``Store.has_table``), at ``at`` (an ISO time: an expired
    copy's yardstick): its answer."""
    refused, digest_key = delta_key(store, ws)
    if refused is not None:
        return refused
    tables = steps_by_table(store, steps)
    differences: list[dict[str, Any]] = []
    rows = 0
    try:
        for table, names in tables.items():
            tally: Tally = Counter()
            undone = undone_step(store, ws, table, names, tally, renew)
            if undone is not None:
                return undone
            rows += held(store, ws, table, digest_key, renew, tally, at)
            differences += tally_differences(table, tally)
    except LockLost:
        return {'status': REFUSED, 'reason': LOCK_LOST}
    if differences:
        return {'status': REFUSED, 'reason': ROWS_DIFFER, 'differences': differences}   # at most one per copy family
    return {'status': READY, 'summary': {'rows_verified': rows, 'tables_verified': len(tables)}}


def _claimed_by(store: m2.Store, ws: str, renew: Callable[[], bool]) -> set[str]:
    """The project ids whose claim names ``ws``: voc-projects' rows outside every workspace walked strongly
    consistent (``Store.scan_page``), the hold renewed before each page."""
    found: set[str] = set()
    cursor: Mapping[str, Any] | None = None
    while True:
        if not renew():
            raise LockLost
        items, cursor = store.scan_page(PROJECTS_TABLE, cursor)
        for item in items:
            pk = str(item.get('pk', ''))
            if pk.startswith(CLAIM_PREFIX) and item.get('sk') == CLAIM_SK and item.get(WORKSPACE_FIELD) == ws:
                found.add(pk.removeprefix(CLAIM_PREFIX))
        if cursor is None:
            return found


def verify_projects(store: m2.Store, ws: str, renew: Callable[[], bool]) -> dict[str, Any]:
    """The module docstring's projects check for default ``ws``: its answer (voc-projects is in every deployment)."""
    deployment = {str(row['sk']) for row in store.query_partition(PROJECTS_TABLE, PROJECT_REGISTRY_PK)}
    default = {str(row['sk']) for row in store.query_partition(PROJECTS_TABLE, f'WS#{ws}#{PROJECT_REGISTRY_PK}')}
    try:
        claimed = _claimed_by(store, ws, renew)
    except LockLost:
        return {'status': REFUSED, 'reason': LOCK_LOST}
    counts = {'missing': len(deployment - default), 'extra': len(default - deployment),
              'unclaimed': len(default - claimed), 'claimed_outside': len(claimed - default)}
    if any(counts.values()):
        return {'status': REFUSED, 'reason': PROJECTS_DIFFER, **counts}
    return {'status': READY, 'summary': {'projects_verified': len(default)}}


def members_held(store: m2.Store, ws: str, renew: Callable[[], bool]) -> dict[str, object]:
    """Default's members by sub, each its row's role: its control partition's ``MEMBER#`` rows, a Query page at a
    time, the hold renewed before each page is asked for."""
    held: dict[str, object] = {}
    pages = iter(store.records(ws, MEMBER_PREFIX))
    while True:
        if not renew():
            raise LockLost
        page = next(pages, None)
        if page is None:
            return held
        for row in page:
            held[str(row['sk']).removeprefix(MEMBER_PREFIX)] = row.get('role')


def verify_members(store: m2.Store, ws: str, renew: Callable[[], bool]) -> dict[str, Any]:
    """The module docstring's members check for default ``ws``: its answer."""
    expected = {str(account.sub): role for account, role in store.members()}
    try:
        held = members_held(store, ws, renew)
    except LockLost:
        return {'status': REFUSED, 'reason': LOCK_LOST}
    both = set(expected) & set(held)
    counts = {'missing': len(set(expected) - set(held)), 'extra': len(set(held) - set(expected)),
              'role_differs': sum(1 for sub in both if expected[sub] != held[sub])}
    if any(counts.values()):
        return {'status': REFUSED, 'reason': MEMBERS_DIFFER, **counts}
    by_role = Counter(str(role) for role in expected.values())
    return {'status': READY, 'summary': {'members_verified': len(expected), **{f'members_{role}': count
                                                                             for role, count in sorted(by_role.items())},
                                         'accounts_in_neither_group': store.neither_group()}}   # a note, never a stop


def verify_objects_gone(store: m2.Store, ws: str, renew: Callable[[], bool]) -> dict[str, Any]:
    """The module docstring's check of delta-gone's object half for default ``ws``, in the delta pass
    ``store.delta``: its answer."""
    if not store.delta:
        return {'status': REFUSED, 'reason': DELTA_ONLY}
    gone: dict[str, int] = {}
    expired: dict[str, int] = {}
    named: list[dict[str, str]] = []
    for walk in m2.objects_gone.WALKS:
        if not renew():
            return {'status': REFUSED, 'reason': LOCK_LOST}
        try:
            bucket = m2.walk_bucket(store, walk)
        except m2.m1.SetupError:
            return {'status': REFUSED, 'reason': m2.OBJECTS_BUCKET_MISSING, 'family': walk.family}
        if not bucket:
            continue   # no such bucket in the deployment (the engineering one without its agents)
        row = store.checkpoint(m2.objects_gone_key(ws, walk.family, store.delta)) or {}
        if not row.get('done'):
            return {'status': REFUSED, 'reason': DELTA_NOT_DONE, 'step': m2.DELTA_GONE, 'family': walk.family}
        if count := int(row.get('gone', 0)):
            gone[walk.family] = count
            named += [{'family': walk.family, 'key': key}
                      for key in m2.objects_gone_keys(store, ws, walk.family, m2.GONE_NAMED - len(named))]
        if count := int(row.get('expired', 0)):
            expired[walk.family] = count
    if gone:
        labelled, fault = m2.labelled_gone(store, named, ws)
        return {'status': REFUSED, 'reason': OBJECTS_GONE, 'objects_gone': gone, 'objects_gone_named': labelled,
                **m2.labels_unread(fault)}
    return {'status': READY, 'summary': {**({'objects_expired': expired} if expired else {})}}


def _done_record(store: m2.Store, ws: str, sort_key: str, field: str) -> Mapping[str, Any] | None:
    """A one-record step's record of this delta pass (``record_key``), when it is done and holds its digest ``field``
    in its step's shape (the plugins' a mapping, a credential's a text): a done record without it is never read as
    nothing to check."""
    record = store.checkpoint(m2.record_key(ws, sort_key, store.delta))
    if not record or not record.get('done'):
        return None
    shape = Mapping if field == 'digests' else str
    return record if isinstance(record.get(field), shape) else None


def _same(digest_key: bytes, value: Mapping[str, Any] | None, digest: object) -> bool:
    return (value is not None and isinstance(digest, str)
            and copier.keyed_digest(digest_key, copier.canonical(value)) == digest)


def _read(reader: Callable[[], Mapping[str, Any]]) -> Mapping[str, Any] | None:
    """What a default reader gives, None for a value it refuses (``MalformedCredentials``: a hand edit)."""
    try:
        return reader()
    except MalformedCredentials:
        return None


#: The plugins step's record fields that name plugins (``_migrate_plugins``): each a mapping keyed by plugin id.
_PLUGIN_NAME_FIELDS: Final = ('digests', 'targets', m2.CLEARED)


class StrayRecord(ValueError):
    """A plugins record naming no plugin id, or with a name field that is no mapping (a hand edit: the step writes
    neither)."""


def _recorded_plugins(store: m2.Store, ws: str) -> set[str]:
    """Every plugin any record of the plugins step names (M2's and every delta pass's, ``step_records``): StrayRecord
    for a name that is no plugin id or a field that is no mapping, never one read as a parameter's path."""
    names: set[str] = set()
    for row in store.step_records(ws, m2.PLUGINS_RECORD_SK):
        for field in _PLUGIN_NAME_FIELDS:
            value = row.get(field)
            if value is None:
                continue
            if not isinstance(value, Mapping):
                raise StrayRecord(field)
            names |= {str(name) for name in value}
    if not all(m2.is_valid_plugin_identifier(name) for name in names):
        raise StrayRecord('name')
    return names


def _plugins_differ(store: m2.Store, ws: str, digest_key: bytes, record: Mapping[str, Any]) -> list[str]:
    """The plugins whose settings in default are not what the pass's record put (its ``digests``), and those it did
    not put that default holds any of (every plugin of the checkout, ``known_plugins``, and every one any record of
    the step names, ``_recorded_plugins``: what an earlier pass put or cleared): by plugin id, never a value. A value
    default's reader refuses differs."""
    digests: Mapping[str, Any] = record['digests']
    others = (set(store.known_plugins()) | _recorded_plugins(store, ws)) - set(digests)
    differ = [plugin for plugin, digest in digests.items()
              if not _same(digest_key, _read(lambda plugin=plugin: store.default_plugin_values(ws, plugin)), digest)]
    for plugin in others:
        held = _read(lambda plugin=plugin: store.default_plugin_values(ws, plugin))
        if held is None or held:   # malformed, or any setting held
            differ.append(plugin)
    return sorted(differ)


def _credential(store: m2.Store, ws: str, family: str) -> Mapping[str, Any] | None:
    """What default holds of a credential, shaped as its step digests it (``_copy_credential``'s ``value``): the
    design tools' tokens; the Radar's Exa key as ``{'api_key': key or ''}``; None for a value default's reader
    refuses (malformed)."""
    if family == m2.DESIGN_TOOLS:
        return _read(lambda: store.default_design_tools(ws))
    return _read(lambda: {'api_key': store.default_exa_key(ws) or ''})


def verify_settings(store: m2.Store, ws: str, renew: Callable[[], bool]) -> dict[str, Any]:
    """The module docstring's one-record steps check for default ``ws``, in the delta pass ``store.delta``: its
    answer."""
    refused, digest_key = delta_key(store, ws)
    if refused is not None:
        return refused
    if not renew():
        return {'status': REFUSED, 'reason': LOCK_LOST}
    plugins = _done_record(store, ws, m2.PLUGINS_RECORD_SK, 'digests')
    if plugins is None:
        return {'status': REFUSED, 'reason': DELTA_NOT_DONE, 'step': m2.PLUGINS}
    differ: dict[str, Any] = {}
    try:
        found = _plugins_differ(store, ws, digest_key, plugins)
    except StrayRecord:
        return {'status': REFUSED, 'reason': PLUGIN_RECORD_STRAY}
    if found:
        differ[m2.PLUGINS] = found
    for family, sort_key in ((m2.DESIGN_TOOLS, m2.DESIGN_TOOLS_RECORD_SK), (m2.RADAR_EXA, m2.RADAR_EXA_RECORD_SK)):
        record = _done_record(store, ws, sort_key, 'digest')
        if record is None:
            return {'status': REFUSED, 'reason': DELTA_NOT_DONE, 'step': family}
        if not _same(digest_key, _credential(store, ws, family), record['digest']):
            differ[family] = True
    if differ:
        return {'status': REFUSED, 'reason': SETTINGS_DIFFER, 'differences': differ}
    return {'status': READY, 'summary': {'plugins_verified': len(plugins['digests']), 'credentials_verified': 2}}

