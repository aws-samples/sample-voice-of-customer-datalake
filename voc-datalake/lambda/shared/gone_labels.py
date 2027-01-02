"""Why a source M3's delta found gone from the deployment went: ``erased`` or ``gone (no tombstone)`` (7.603.00;
the owner's answers A and B of 12-15). ONE rule (``label_of``, ``erased_ids``, ``source_runs``,
``run_covering``), so every reader of gone keys (scripts/workspaces/migrate_copy.py, migration_verify.py) judges
whether a key's source was erased alike; the one reader that deletes copies, voc-retention's ``erase_gone_copies``
(jobs/retention/gone_copies.py), takes this rule too and keeps its own of which families it may delete
(``DELETABLE``): a change here changes what it deletes (its tests go red on a widened ``ERASED_MODES``).

**A key names its deployment item** (``label_of``) in two families only: a Silver version,
``silver/{platform}/{feedback_id}/...``, outright; a per-item raw archive, ``raw/{platform}/{Y}/{M}/{D}/{stem}...``
(shared/raw_versions.py ``parse_item_key``), whose plain stem is the item's own message id (shared/archive_keys.py),
its ``feedback_id`` derived as the processor derives it (shared/feedback_keys.py ``feedback_item_id``), or for a
feedback form's submission the ``feedback_id`` itself (``STEM_IS_FEEDBACK_ID``). A hashed or ``noid-`` stem, a whole
file, and every key of the other families (memory-imports, processed, engineering) name none. A manual import's
archive under ``raw/{source_id}/`` is labelled as if its folder were a platform: in practice its derived id finds no
tombstone, and rule B is what covers it.

**A source is erased** (``label``) when a deployment tombstone of its item (``AUDIT#tombstone#{platform}`` /
``{feedback_id}``) has a mode of ``ERASED_MODES``, an erasure's or a retention window's, and was deleted after
default's copy's newest version (A, with its time bound: ``tombstone_covers``; a copy made after its item's erasure is not that erasure's, and a time unknown never covers). A key a
tombstone covers but not by time is judged by rule B. Or, for a raw or Silver
key (B), when a completed whole-source erasure of the deployment's own data (an ``AUDIT#retention`` run row: ``mode``
``erase``, ``field`` ``source``, ``status`` ``completed``, no ``workspace_id`` nor ``job_workspace_id``) swept the
folder the key lies under (shared/retention.py ``raw_source_prefix``, ``silver_source_prefix``) and started after
every version of default's copy was made (its newest, every version dated: the source was there then, so that erasure
should have reached it). Anything else is ``gone (no tombstone)``, never erased: a time unknown, or an unread read,
never counts."""
from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Final

from shared.app_feedback_tag import FEEDBACK_FORM_SOURCE
from shared.batch_get import batch_get_all
from shared.dynamo_paging import query_all
from shared.feedback_keys import feedback_item_id
from shared.migration_freeze import aware_time
from shared.raw_versions import RAW_PREFIX, parse_item_key
from shared.reprocess_jobs import STATUS_COMPLETED
from shared.retention import JOB_WORKSPACE_FIELD, RETENTION_AUDIT_PK, raw_source_prefix, silver_source_prefix
from shared.silver_provenance import SILVER_PREFIX
from shared.ws_repo import TOMBSTONE_PARTITION_PREFIX, WORKSPACE_FIELD

#: A gone-copies job's counters (jobs/retention/gone_copies.py ``COUNTERS``, its job row's; shared/catalogue_jobs.py).
GONE_COPIES_COUNTERS: Final = ('gone_read', 'gone_copies_erased', 'gone_unlabelled', 'gone_not_erased',
                               'gone_copy_source_back', 'gone_copy_absent')

ERASED: Final = 'erased'
NO_TOMBSTONE: Final = 'gone (no tombstone)'
#: The families whose keys name the item they hold (``label_of``), each by its source prefix.
LABELLED: Final[Mapping[str, str]] = {'raw': RAW_PREFIX, 'silver': SILVER_PREFIX}
#: The raw sources whose per-item archive's stem is the item's ``feedback_id`` itself, not its message id
#: (LOCKSTEP shared/feedback_form_raw.py ``archive_submission``).
STEM_IS_FEEDBACK_ID: Final = frozenset({FEEDBACK_FORM_SOURCE})
#: The tombstones whose source counts as erased: an erasure's, and a retention window's (the owner's A, 12-15 08:56,
#: on D5: the deployment's own retention removed the source, and its copy goes the same way).
ERASED_MODES: Final = frozenset({'erase', 'retention'})
#: The audit rows of a whole-source erasure (the owner's B): runs.py ``write_audit``'s partition, its ``field``.
SOURCE_RUN_FIELD: Final = 'source'
#: The whole-source runs one read takes, at most (``SourceRunsTooMany`` past it; far fewer exist).
MAX_SOURCE_RUNS: Final = 1_000

_PLAIN: Final = re.compile(r'\A[A-Za-z0-9_-]{1,64}\Z')   # LOCKSTEP shared/archive_keys.py _PLAIN_STEM_RE
#: ``silver/{platform}/{feedback_id}/{file}``: a Silver version's key has at least these segments.
_SILVER_PARTS: Final = 4


class TombstonesUnreadable(RuntimeError):
    """A tombstone read left keys unread: never read as not erased."""


class SourceRunsTooMany(RuntimeError):
    """The whole-source runs' read passed ``MAX_SOURCE_RUNS``: named, never read as no run."""


def label_of(family: str, source: str) -> tuple[str, str] | None:
    """The deployment item ``(source_platform, feedback_id)`` the source key ``source`` of ``family`` holds, or None
    when the key names none (the module docstring)."""
    parts = source.split('/')
    if family == 'silver' and len(parts) >= _SILVER_PARTS and source.startswith(SILVER_PREFIX):
        platform, feedback_id = parts[1], parts[2]
        return (platform, feedback_id) if _PLAIN.match(platform) and _PLAIN.match(feedback_id) else None
    if family == 'raw' and source.startswith(LABELLED['raw']):
        archive = parse_item_key(source)
        platform = parts[1]
        if archive is None or not _PLAIN.match(archive.stem) or not _PLAIN.match(platform):
            return None
        return platform, (archive.stem if platform in STEM_IS_FEEDBACK_ID else feedback_item_id(platform, archive.stem))
    return None


def tombstone_key(platform: str, feedback_id: str) -> dict[str, str]:
    """A deployment item's tombstone's key (LOCKSTEP jobs/retention/copies.py ``tombstone_key``, no scope)."""
    return {'pk': f'{TOMBSTONE_PARTITION_PREFIX}{platform}', 'sk': feedback_id}


def erased_ids(aggregates: Any, labels: Sequence[tuple[str, str]]) -> dict[tuple[str, str], dict[str, str]]:
    """Of ``labels``, those a deployment erasure tombstone covers (``ERASED_MODES``), each with that tombstone's key,
    mode, basis and ``deleted_at`` (whether it covers a copy is ``tombstone_covers``'s)."""
    keys = list({(platform, feedback_id): tombstone_key(platform, feedback_id)
                 for platform, feedback_id in labels}.values())
    if not keys:
        return {}
    names = {'#pk': 'pk', '#sk': 'sk', '#mode': 'mode', '#basis': 'legal_basis', '#at': 'deleted_at'}
    rows = batch_get_all(aggregates, keys, failure=TombstonesUnreadable('Tombstones could not be read'),
                         read_options={'ProjectionExpression': ', '.join(names), 'ExpressionAttributeNames': names})
    found: dict[tuple[str, str], dict[str, str]] = {}
    for row in rows:
        if row.get('mode') in ERASED_MODES:
            platform = str(row['pk']).removeprefix(TOMBSTONE_PARTITION_PREFIX)
            found[(platform, str(row['sk']))] = {
                'pk': str(row['pk']), 'sk': str(row['sk']), 'mode': str(row['mode']),
                **({'legal_basis': str(row['legal_basis'])} if row.get('legal_basis') else {}),
                **({'deleted_at': str(row['deleted_at'])} if row.get('deleted_at') else {})}
    return found


def tombstone_covers(cover: Mapping[str, str], copied: datetime | None) -> bool:
    """Whether a tombstone (``erased_ids``) covers a copy whose newest version was made at ``copied``
    (``newest_version``): only when its ``deleted_at`` is after it (rule A's time bound, as rule B
    bounds a run by its start: a copy made after the erasure is not that erasure's). False when either time is
    unknown (no versions read, an undated one, a tombstone with no time, or one with no offset)."""
    deleted = aware_time(cover.get('deleted_at'))
    return deleted is not None and copied is not None and deleted > copied


@dataclass(frozen=True)
class SourceRun:
    """A completed whole-source erasure of the deployment (the owner's B): the folders it swept (shared/retention.py
    ``raw_source_prefix``, ``silver_source_prefix``), when it started, and what a copy's tombstone cites."""

    prefixes: tuple[str, ...]
    started: datetime
    cover: Mapping[str, str]


def source_runs(aggregates: Any) -> list[SourceRun]:
    """Every completed whole-source erasure of the deployment's own data in ``AUDIT#retention`` (mode ``erase``,
    ``field: source``, no workspace named: a workspace's job erased that workspace's data, never the deployment's),
    strongly consistent, its key, source, start and basis only (engineering_lineage.py ``audited_sources`` reads the
    partition so too); SourceRunsTooMany past ``MAX_SOURCE_RUNS``."""
    names = {'#pk': 'pk', '#sk': 'sk', '#src': 'source', '#at': 'started_at', '#basis': 'legal_basis', '#f': 'field',
             '#m': 'mode', '#s': 'status', '#w': WORKSPACE_FIELD, '#j': JOB_WORKSPACE_FIELD}
    rows = query_all(aggregates, {
        'KeyConditionExpression': '#pk = :pk', 'ConsistentRead': True,
        'ProjectionExpression': '#sk, #src, #at, #basis',
        'FilterExpression': '#f = :source AND #m = :erase AND #s = :done AND attribute_not_exists(#w) '
                            'AND attribute_not_exists(#j)',
        'ExpressionAttributeNames': names,
        'ExpressionAttributeValues': {':pk': RETENTION_AUDIT_PK, ':source': SOURCE_RUN_FIELD, ':erase': 'erase',
                                      ':done': STATUS_COMPLETED}}, max_items=MAX_SOURCE_RUNS + 1)
    if len(rows) > MAX_SOURCE_RUNS:
        raise SourceRunsTooMany(RETENTION_AUDIT_PK)
    found: list[SourceRun] = []
    for row in rows:
        source, started = str(row.get('source') or ''), aware_time(row.get('started_at'))
        prefixes = tuple(prefix for prefix in (raw_source_prefix(source), silver_source_prefix(source)) if prefix)
        if prefixes and started is not None:
            # the run row's own shape, so an auditor reads what covered the copy: a whole-source erasure's run
            found.append(SourceRun(prefixes, started, {
                'pk': RETENTION_AUDIT_PK, 'sk': str(row['sk']), 'mode': 'erase', 'field': SOURCE_RUN_FIELD,
                **({'legal_basis': str(row['legal_basis'])} if row.get('legal_basis') else {})}))
    return found


def run_covering(runs: Sequence[SourceRun], source: str, copied: datetime | None) -> SourceRun | None:
    """The first run (by its start) whose folders hold ``source`` and that started after every version of the copy
    was made (``copied``, its newest: the source was there then, so that erasure should have reached each; a version
    copied after the run, of a source made again since, is never under it), or None (none, or a time unknown)."""
    if copied is None:
        return None
    covering = [run for run in runs if source.startswith(run.prefixes) and run.started > copied]
    return min(covering, key=lambda run: run.started) if covering else None


def newest_version(versions: Sequence[Mapping[str, Any]]) -> datetime | None:
    """A copy's newest version's time (its versions and delete markers of the exact key), None when any is undated or
    there is none (every version dated)."""
    times = [at for at in (entry.get('LastModified') for entry in versions) if isinstance(at, datetime)]
    return max(times) if times and len(times) == len(versions) else None


def label(named: Sequence[Mapping[str, str]], *, erased: Callable[[list[tuple[str, str]]], Mapping[Any, Any]],
          runs: Callable[[], Sequence[SourceRun]],
          versions: Callable[[str], Sequence[Mapping[str, Any]]]) -> list[dict[str, str]]:
    """Each named gone source (``{'family', 'key'}``) with its ``kind``: ``ERASED`` or ``NO_TOMBSTONE``. The reads are
    the caller's: ``erased`` (``erased_ids`` of the labels), ``versions`` (default's copy's versions of a source key,
    read once for a key a tombstone covers or some run's folders hold) and ``runs`` (``source_runs``, read once, only
    when a raw or Silver key no tombstone covers by time is named)."""
    labels = {(item['family'], item['key']): label_of(item['family'], item['key']) for item in named}
    found = [each for each in labels.values() if each is not None]
    covered = erased(found) if found else {}
    newest: dict[str, datetime | None] = {}
    whole: list[Sequence[SourceRun]] = []

    def copied(key: str) -> datetime | None:
        if key not in newest:
            newest[key] = newest_version(versions(key))
        return newest[key]

    def kind(item: Mapping[str, str]) -> str:
        tombstone = covered.get(labels[(item['family'], item['key'])])
        if tombstone is not None and tombstone_covers(tombstone, copied(item['key'])):
            return ERASED
        if item['family'] not in LABELLED:
            return NO_TOMBSTONE
        if not whole:
            whole.append(runs())
        if any(item['key'].startswith(run.prefixes) for run in whole[0]) and run_covering(
                whole[0], item['key'], copied(item['key'])):
            return ERASED
        return NO_TOMBSTONE

    return [{**item, 'kind': kind(item)} for item in named]
