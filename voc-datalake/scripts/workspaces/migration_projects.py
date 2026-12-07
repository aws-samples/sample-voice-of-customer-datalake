"""3h-M2, the voc-projects wave, P1, and P2's rules for rows naming objects (docs/multi-workspace.md, the row
families' "Projects" and "Comment threads"): the rules of the ``projects`` and ``project_links`` copy steps that the
generic engine (migration_copy.py) does not hold. The steps are scripts/workspaces/migrate_copy.py's; this module holds
the decisions, every store injected; the objects themselves are migration_row_objects.py's.

- **Registered before anything they name** (``Registries``, ``register_page``): default's hard delete reaches a
  project's partitions only through its registry row, ``WS#{d}#PROJECT_IDS`` / ``{id}`` (jobs/workspace_delete/
  sweeps.py, shared/project_keys.py ``project_partitions``: voc-projects' own and versions partitions, voc-participants'
  links), and a series' comment threads only through the series' row in its project's partition, ``WS#{d}#PROJECT#{id}``
  / ``COMMENT_SERIES#{series}`` (``comment_series_key``). So before a page's rows are copied, each row's project
  registry row and each comment row's series row are put in default first, made from the deployment's own registries
  (``PROJECT_IDS`` / ``{id}``, ``COMMENT_SERIES_IDS`` / ``{project}#{series}``, read whole under each page's lock, so
  a page is judged on registries as fresh as itself: two Queries of one row per project and series a page, a cost
  that grows with pages x registry size, small beside the page's own 5,000 writes): exactly the rows the
  Scan copies when it reaches those registries (equal but for the migration's two attributes, so counted ``already``
  then). A project's registry row goes in one transaction with its claim (``PROJECT_ID#{id}`` / ``CLAIM`` naming
  default, shared/ws_repo.py ``claim_project_id``, ``claimed_at`` the registry row's ``created_at``), as a
  workspace's create writes them.
- **The series registry becomes the project's list** (``projects_item``): a ``COMMENT_SERIES_IDS`` row is copied as the
  row a workspace keeps instead (``comment_series_item``: ``series_id`` and ``listed_at``, in the project's
  partition); a copy under ``WS#{d}#COMMENT_SERIES_IDS`` is a partition no reader nor the delete reads.
- **Nothing unregistered is copied** (``check_row``): a project partition's row (``PROJECT#{id}``,
  ``DOCUMENT_VERSIONS#PROJECT#{id}``, a link's ``PROJECT#{id}`` in voc-participants) whose id the deployment's registry
  does not hold, or a ``DCOMMENTS#{project}#{series}`` row whose series it does not, refuses the step
  (``unregistered_partition``): default's delete would never find its copy. An id the delete would not follow (a
  project id not ``LONG_OPAQUE_ID_RE``, a series id not ``SERIES_ID_RE``: the delete drops such a registry row and
  reaches nothing) refuses too (``malformed_id``), and so does a registry row the copy cannot rebuild
  (``malformed_registry``). A registered series of a project the registry does not hold is a deleted project's
  leftover threads (``orphan_comment_series``: scripts/projects/sweep_deleted_project_reviews.py removes them), and a
  verification fixture's project is named apart (``verification_fixture_project``).
- **Objects** (P2, migration_row_objects.py): a persona's avatar, a product document's two keys and a prototype's page are
  copied under ``ws/{d}/`` before their row, and the row rewritten to name the copies; any other object reference
  (``check_objects``: one nested in a map or list, another attribute naming an ``s3://`` URI) is refused
  (``object_not_moved``).
- **A voice session's pointer** (``PROJECT#{id}`` / ``VOICE#{session}``) moves with its project; the session's own row
  (``VOICE#{session}`` / ``SESSION``, the relay's partition, the kept family ``voice_sessions``) does not. A row
  naming no workspace is decided by its pointer alone (shared/voice_sessions.py ``session_row``), and M3 stamps
  default's id on each such row after the mark, so default's hard delete reaches it from then: a precondition of M3
  (docs/multi-workspace.md, "The voice sessions"). Until then nothing of the session is default's.
- **The listing index** (``check_listing_index``): a row's ``gsi1pk`` is ``TYPE#PROJECT`` on a project's ``META``, or
  its own project's ``PROJECT#{id}#DOCUMENTS`` / ``#PERSONAS``, or absent; anything else refuses
  (``unknown_listing_index``).
- **A claim elsewhere stops the step** (``check_claims``, read for every project of a page before any write, and
  ``register_project``): a claim of one of the deployment's ids naming another workspace than default, or none, is an
  id in two places (``claimed_elsewhere``), never overwritten.
- **The claim until the mark:** default is ``migrating``, so every reader that resolves by claim answers nothing for
  it (the MCP pin's fallback, through ``current_context``; the product-doc extractor's ``_require_admitted``), and the
  deployment's own rows keep serving. M1's precondition 5 counts every claim but those naming the migration's own
  default (migrate_default.py ``project_claims``).
"""
from __future__ import annotations

import sys
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'lambda'))  # shared.*, as migration_copy.py puts it

import migration_copy as copier
import migration_row_objects as objects

from shared.migration_writes import MIGRATED_AT
from shared.project_keys import SERIES_ID_RE, comment_series_item
from shared.project_writes import is_verification_fixture_project
from shared.row_ids import LONG_OPAQUE_ID_RE
from shared.ws_repo import WorkspaceScope

FAMILY: Final = 'projects'
PROJECT_REGISTRY_PK: Final = 'PROJECT_IDS'
SERIES_REGISTRY_PK: Final = 'COMMENT_SERIES_IDS'
PROJECT_PREFIX: Final = objects.PROJECT_PREFIX
VERSIONS_PREFIX: Final = 'DOCUMENT_VERSIONS#PROJECT#'
COMMENTS_PREFIX: Final = 'DCOMMENTS#'
PROJECT_TYPE_INDEX: Final = 'TYPE#PROJECT'
PROJECT_INDEX_SUFFIXES: Final = ('#DOCUMENTS', '#PERSONAS')
UNREGISTERED_PARTITION: Final = 'unregistered_partition'
UNKNOWN_LISTING_INDEX: Final = 'unknown_listing_index'
MALFORMED_ID: Final = 'malformed_id'
MALFORMED_REGISTRY: Final = 'malformed_registry'
#: A claim of one of the deployment's project ids that names another workspace than default: an id in two places.
CLAIMED_ELSEWHERE: Final = 'claimed_elsewhere'
#: Default's key for a registry row is taken by another item (neither equal nor the migration's own earlier copy).
REGISTRY_DIFFERS: Final = 'registry_differs'
#: A row naming an object no rewrite follows: the three a project's rows name (a persona's avatar, a product
#: document's two keys, a prototype's page) are copied under ``ws/{d}/`` and their rows rewritten (P2,
#: migration_row_objects.py); any other reference (one nested in a map or list, another attribute naming an ``s3://``
#: URI) is refused, never copied naming an object default does not own (docs/multi-workspace.md's "What moves": an
#: attribute holding a deployment key no rewrite lists is named and refused).
OBJECT_NOT_MOVED: Final = 'object_not_moved'
#: A verification fixture's project (``proj_vf_…``, shared/project_writes.py ``is_verification_fixture_project``):
#: never registered by design, so its rows would be ``unregistered_partition``; named apart, for the operator to
#: remove the fixture data before the migration.
VERIFICATION_FIXTURE: Final = 'verification_fixture_project'
#: The attributes that hold an object's key or URL on a project's rows (shared/avatar.py ``avatar_url``; a product
#: document's ``s3_raw_key`` and ``s3_extracted_key``), the copy's own at a row's top level (migration_row_objects.py
#: ``moves_of``), refused anywhere deeper.
OBJECT_ATTRIBUTES: Final = (objects.AVATAR_ATTRIBUTE, *objects.DOCUMENT_KEY_ATTRIBUTES)
S3_URI_PREFIX: Final = objects.S3_URI_PREFIX
#: The names an attribute holding an object's key or URL ends with (``s3_raw_key``, ``prototype_url``, ``…_uri``).
OBJECT_NAME_SUFFIXES: Final = ('_key', '_uri', '_url')
#: How deep ``check_objects`` reads a row's maps and lists (DynamoDB's own limit is 32).
OBJECT_WALK_DEPTH: Final = 32
#: A commented series whose project the project registry does not hold: threads a project deleted before 7.200.00
#: left (scripts/projects/sweep_deleted_project_reviews.py removes them, for the operator to run first).
ORPHAN_COMMENT_SERIES: Final = 'orphan_comment_series'
PROJECT_META_SK: Final = 'META'


class Refused(copier.ItemRefused):
    """A row the projects steps will not copy: the engine's ItemRefused for the family (``projects``), with its
    ``reason`` (a fixed code), so the copy step stops on it as on every family's rule (migrate_copy.py)."""

    def __init__(self, reason: str) -> None:
        super().__init__(FAMILY, reason)


@dataclass(frozen=True)
class Registries:
    """The deployment's two registries as one run reads them: each project id's registry row, each commented
    series' (by ``{project}#{series}``)."""

    projects: Mapping[str, Mapping[str, Any]]
    series: Mapping[str, Mapping[str, Any]]


def registries(project_rows: Iterable[Mapping[str, Any]], series_rows: Iterable[Mapping[str, Any]]) -> Registries:
    """The two registry partitions' rows, by id. Refused (``malformed_id``) for an id the hard delete would not follow:
    copied, its row would be dropped and nothing it names reached."""
    projects: dict[str, Mapping[str, Any]] = {}
    for row in project_rows:
        project = str(row.get('sk', ''))
        if not LONG_OPAQUE_ID_RE.fullmatch(project):
            raise Refused(MALFORMED_ID)
        projects[project] = row
    series: dict[str, Mapping[str, Any]] = {}
    for row in series_rows:
        project, series_id = series_ids(row)
        series[f'{project}#{series_id}'] = row
    return Registries(projects, series)


def series_ids(row: Mapping[str, Any]) -> tuple[str, str]:
    """A series registry row's project id and series id from its sort key (``{project}#{series}``); Refused
    (``malformed_id``) for either not shaped like one. The one check ``registries`` and ``series_listing`` share, so
    a row is named alike whichever meets it first."""
    project, _, series_id = str(row.get('sk', '')).partition('#')
    if not LONG_OPAQUE_ID_RE.fullmatch(project) or not SERIES_ID_RE.fullmatch(series_id):
        raise Refused(MALFORMED_ID)
    return project, series_id


def project_of(pk: str) -> str | None:
    """The project id a project partition names (``PROJECT#{id}``, ``DOCUMENT_VERSIONS#PROJECT#{id}``), else None."""
    for prefix in (VERSIONS_PREFIX, PROJECT_PREFIX):
        if pk.startswith(prefix):
            rest = pk[len(prefix):]
            return rest if rest and '#' not in rest else None
    return None


@dataclass(frozen=True)
class Needs:
    """What a source row needs registered in default before its copy: a project id's registry row (and claim), a
    commented series' row (``{project}#{series}``)."""

    project: str | None = None
    series: str | None = None


def needs(item: Mapping[str, Any], found: Registries) -> Needs:
    """The registry rows ``item`` (a source row of the family) needs, each one the deployment's registries hold;
    Refused (``unregistered_partition``) for a row whose project or series they do not."""
    pk, sk = str(item.get('pk', '')), str(item.get('sk', ''))
    # A registry's own row must be one the registries' read held too: the deployment keeps serving, so one written
    # after that read and before the Scan is refused (a rerun reads it), never a KeyError.
    if pk == PROJECT_REGISTRY_PK:
        if sk not in found.projects:
            raise Refused(UNREGISTERED_PARTITION)
        return Needs(project=sk)
    if pk == SERIES_REGISTRY_PK or pk.startswith(COMMENTS_PREFIX):
        series = sk if pk == SERIES_REGISTRY_PK else pk[len(COMMENTS_PREFIX):]
        if series not in found.series:
            raise Refused(UNREGISTERED_PARTITION)
        project = series.partition('#')[0]
        if project not in found.projects:  # a registered series of a project the project registry does not hold
            _unregistered_project(project, ORPHAN_COMMENT_SERIES)
        return Needs(project=project, series=series)
    project = project_of(pk)
    if project is None:
        raise Refused(UNREGISTERED_PARTITION)
    if project not in found.projects:
        _unregistered_project(project, UNREGISTERED_PARTITION)
    return Needs(project=project)


def _unregistered_project(project: str, reason: str) -> None:
    """Refused for a row of a project the registry does not hold: a verification fixture's by its own reason
    (``verification_fixture_project``), any other by ``reason``."""
    raise Refused(VERIFICATION_FIXTURE if is_verification_fixture_project(project) else reason)


def check_objects(item: Mapping[str, Any], *, follows_objects: bool = False) -> None:
    """Refused (``object_not_moved``) for a row naming an object the step does not follow: one of
    ``OBJECT_ATTRIBUTES`` anywhere, or any other attribute named like a key, a URI or a URL (``OBJECT_NAME_SUFFIXES``)
    naming an ``s3://`` URI, at any depth. In a step that copies objects (``follows_objects``: migrate_copy.py
    ``ROW_OBJECT_STEPS``) the copy's own references are its to follow: those three at a project row's top level and a
    prototype row's object attributes, which it drops (migration_row_objects.py ``moves_of``, which refuses what it
    cannot). Any other step (``project_links``) refuses them all, as no copy of theirs is made. People's text (a
    comment, a version's body) is never read for a URI: an attribute is judged by its name."""
    if not follows_objects:
        if _names_an_object(item, OBJECT_WALK_DEPTH) or any(item.get(name) for name in objects.dropped_attributes(item)):
            raise Refused(OBJECT_NOT_MOVED)
        return
    top = {name: value for name, value in item.items()
           if name not in (*OBJECT_ATTRIBUTES, *objects.dropped_attributes(item))}
    if _names_an_object(top, OBJECT_WALK_DEPTH, top_level=True):
        raise Refused(OBJECT_NOT_MOVED)


def _names_an_object(value: Any, depth: int, *, top_level: bool = False) -> bool:
    """Whether a map (or a list of maps) holds an object's key or URL under one of its names, ``depth`` levels down at
    most (bounded: DynamoDB nests 32 levels; deeper is refused too, never read past). At ``top_level`` the copy's own
    names were taken out by the caller; below it, they too are an object the copy does not follow."""
    if depth <= 0:
        return isinstance(value, (Mapping, list))
    if isinstance(value, list):
        return any(_names_an_object(member, depth - 1) for member in value)
    if not isinstance(value, Mapping):
        return False
    for name, member in value.items():
        if not top_level and name in OBJECT_ATTRIBUTES and member:
            return True
        if (isinstance(member, str) and str(name).endswith(OBJECT_NAME_SUFFIXES)
                and member.startswith(S3_URI_PREFIX)):
            return True
        if isinstance(member, (Mapping, list)) and _names_an_object(member, depth - 1):
            return True
    return False


def check_listing_index(item: Mapping[str, Any]) -> None:
    """Refused (``unknown_listing_index``) unless ``item``'s ``gsi1pk`` (the source's, before default's prefix) is
    absent, ``TYPE#PROJECT``, or its own project's ``PROJECT#{id}#DOCUMENTS`` / ``#PERSONAS``."""
    index = item.get('gsi1pk')
    if index is None:
        return
    pk = str(item.get('pk', ''))
    project = project_of(pk) if pk.startswith(PROJECT_PREFIX) else None
    if index == PROJECT_TYPE_INDEX:  # the projects' list names a project's META only (api/projects.py's create)
        if project is None or item.get('sk') != PROJECT_META_SK:
            raise Refused(UNKNOWN_LISTING_INDEX)
        return
    if project is None or str(index) not in {f'{PROJECT_PREFIX}{project}{suffix}' for suffix in PROJECT_INDEX_SUFFIXES}:
        raise Refused(UNKNOWN_LISTING_INDEX)


def check_row(item: Mapping[str, Any], found: Registries, *, follows_objects: bool = False) -> None:
    """Every rule a source row of the family must pass before anything of its page is written: its partition
    registered (``needs``), its listing index, no object the step does not follow (``check_objects``), and its
    registry rows rebuildable (``claimed_at``, ``series_listing``)."""
    wanted = needs(item, found)
    check_listing_index(item)
    check_objects(item, follows_objects=follows_objects)
    if wanted.project is not None:
        claimed_at(found.projects[wanted.project])
    if wanted.series is not None:
        series_listing(found.series[wanted.series])


def page_projects(items: Iterable[Mapping[str, Any]], found: Registries) -> list[str]:
    """The project ids a page's rows need registered (``needs``), each once, sorted."""
    return sorted({each.project for each in (needs(item, found) for item in items) if each.project is not None})


def check_claims(projects: Iterable[str], ws: str, claim_of: Callable[[str], str | None]) -> None:
    """Refused (``claimed_elsewhere``) when a claim of one of ``projects`` names another workspace than ``ws``, or
    none (``claim_of`` answers ``''``): read for every project of a page before anything of it is written, in the dry
    run too, so a refusal leaves no project of the page registered."""
    for project in projects:
        claim = claim_of(project)
        if claim is not None and claim != ws:
            raise Refused(CLAIMED_ELSEWHERE)


def claimed_at(row: Mapping[str, Any]) -> str:
    """A project registry row's ``created_at``, the claim's time; Refused (``malformed_registry``) without one."""
    created = row.get('created_at')
    if not isinstance(created, str) or not created:
        raise Refused(MALFORMED_REGISTRY)
    return created


def series_listing(row: Mapping[str, Any]) -> tuple[str, str, str]:
    """A series registry row's project id, series id and ``listed_at``; Refused (``malformed_id``) for an id not shaped
    like one (``series_ids``, as ``registries`` judges it: the step's transform may meet the row first), and
    (``malformed_registry``) when its fields do not match its key. A row with good ids but bad fields is named
    ``malformed_registry`` even when its project is not registered (the guard would have named it
    ``orphan_comment_series``): either refuses before any write."""
    project, series = series_ids(row)
    listed_at = row.get('listed_at')
    if (row.get('series_id') != series or row.get('project_id', project) != project
            or not isinstance(listed_at, str) or not listed_at):
        raise Refused(MALFORMED_REGISTRY)
    return project, series, listed_at


def projects_item(item: dict[str, Any]) -> dict[str, Any]:
    """The family's rewrite after the keys' (migration_copy.py ``Transform``): a series registry row becomes its
    project's list row in default (``comment_series_item``, with the migration's two attributes); every other row as
    the keys' rewrite left it, naming default's copies of its objects (migration_row_objects.py ``rewritten``)."""
    source = item[copier.MIGRATED_FROM]
    if source['pk'] != SERIES_REGISTRY_PK:
        return objects.rewritten(item)  # naming default's copies of its objects (P2), if it names any
    project, series, listed_at = series_listing({**item, 'sk': source['sk']})
    scope = WorkspaceScope(str(item['pk']).split('#', 2)[1])
    return {**comment_series_item(project, series, listed_at, workspace=scope),
            copier.MIGRATED_FROM: source, MIGRATED_AT: item[MIGRATED_AT]}


@dataclass(frozen=True)
class RegistryWrites:
    """What ``register_page`` writes and reads in default (voc-projects), injected.

    ``put_together``: the registry row's copy and its claim in one transaction, each only if absent (False when it was
    cancelled); ``claim_of``: the workspace id a project id's claim names, or None; ``put_claim``: the claim alone, only
    if absent (False when one exists); ``put_new`` / ``existing``: a put only if absent and a strongly consistent read
    at a copy's key; ``same``: whether the item there is the copy (equal) or the migration's own earlier copy."""

    put_together: Callable[[Mapping[str, Any], str, str], bool]
    claim_of: Callable[[str], str | None]
    put_claim: Callable[[str, str], bool]
    put_new: Callable[[Mapping[str, Any]], bool]
    existing: Callable[[Mapping[str, Any]], Mapping[str, Any] | None]
    same: Callable[[Mapping[str, Any], Mapping[str, Any]], bool]


def register_project(copy: Mapping[str, Any], project: str, ws: str, at: str, writes: RegistryWrites) -> bool:
    """Default's registry row for ``project`` (``copy``) and its claim naming ``ws``, each put if absent; True when
    anything was written. Refused (``claimed_elsewhere``) when the claim names another workspace, (``registry_differs``)
    when default's key holds another row; both are put together when neither exists, else what is missing alone."""
    if writes.put_together(copy, project, at):
        return True
    claim = writes.claim_of(project)
    if claim is not None and claim != ws:
        raise Refused(CLAIMED_ELSEWHERE)
    there = writes.existing(copy)
    if there is not None and not writes.same(there, copy):
        raise Refused(REGISTRY_DIFFERS)
    wrote = False
    if claim is None:
        wrote = writes.put_claim(project, at)
        if not wrote and writes.claim_of(project) != ws:
            raise Refused(CLAIMED_ELSEWHERE)  # claimed meanwhile, by another workspace (by default: already there)
    if there is None:
        if not writes.put_new(copy):
            raise Refused(REGISTRY_DIFFERS)  # written meanwhile: nothing but the migration writes default
        wrote = True
    return wrote


def register_series(copy: Mapping[str, Any], writes: RegistryWrites) -> bool:
    """Default's list row of a commented series (``copy``), put if absent; True when written. Refused
    (``registry_differs``) when its key holds another row."""
    if writes.put_new(copy):
        return True
    there = writes.existing(copy)
    if there is None or not writes.same(there, copy):
        raise Refused(REGISTRY_DIFFERS)
    return False


@dataclass(frozen=True)
class Registered:
    """What one page registered: the rows put new, and the ones already there."""

    put: int = 0
    already: int = 0


def register_page(items: Iterable[Mapping[str, Any]], found: Registries, ws: str,
                  copy_of: Callable[[Mapping[str, Any]], Mapping[str, Any]], writes: RegistryWrites) -> Registered:
    """Before a page's rows are copied, each one's registry rows in default (``needs``): every project's registry row
    and claim first, then every series' list row (in its project's partition, so its project is registered before it).
    ``copy_of`` makes a registry row's copy as the Scan would (the keys' rewrite and ``projects_item``). Each registry
    row once per page."""
    rows = list(items)
    projects = page_projects(rows, found)
    series = sorted({each.series for each in (needs(item, found) for item in rows) if each.series is not None})
    put = already = 0
    for project in projects:
        row = found.projects[project]
        if register_project(copy_of(row), project, ws, claimed_at(row), writes):
            put += 1
        else:
            already += 1
    for each in series:
        if register_series(copy_of(found.series[each]), writes):
            put += 1
        else:
            already += 1
    return Registered(put, already)
