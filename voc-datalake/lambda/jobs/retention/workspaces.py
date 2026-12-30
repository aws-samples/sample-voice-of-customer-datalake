"""voc-retention: which workspaces a workspace phase walks, and its counts (7.43.00, projects 3g-b).

Both workspace phases (lineage.py ``workspace_lineage``, project_people.py ``workspace_projects``) walk a list of
workspaces, one at a time, its cursor carrying the page of workspace ids still to do (``ws``, the first being walked)
and, when the list is the platform's, where its listing is:

* the platform's listing (voc-workspaces' ``WORKSPACES`` partition), read in workspace-id order (8.00.00, W7b: its
  index ``gsi1-listing-by-id``, shared/platform_workspaces.py ``listing_ids_by_id_page``, ``ID_PAGE`` a page): the
  deployment's erasure by email (every workspace may hold the address) and a run that de-identified board requests
  (any workspace's artifact may cite one) or deleted items of more workspaces than lineage's list keeps. The id never
  changes, and a rename keeps it (the listing's own sort key is the name, which a rename moves: the walk before W7b
  paged by it, so a rename between two pages could put a workspace behind the cursor), so a rename never moves a
  workspace across the walk's cursor and every listed workspace is walked exactly once. A workspace created
  meanwhile can land behind it (its id is not the newest when two clocks differ), and the index is read eventually
  consistent, so when the listing ends the walk reads it again for the rows created since it began, less ``SKEW``
  for the clocks' drift (``since``), and walks those workspaces again (every step is idempotent). That re-walk pass is
  repeated, from the previous pass's start (less ``SKEW``), while a pass finds a row created since its own start that
  the previous pass did not walk; past ``MAX_REWALKS`` passes, or ``MAX_MOVED`` such rows in one pass, the job fails
  (``ListingKeptMoving``) and an admin runs it again. A cursor carried from before W7b (the listing's own key) starts
  the listing again from the top;
* one named workspace (a workspace's own erasure, ``workspace_id`` on the run): its cursor may only ever carry that
  workspace (``checked_page``: a hand-over naming another, or the listing, fails the job);
* lineage's own list of the workspaces whose items the run deleted (``LINEAGE_WORKSPACES``, runs.py).

The deployment's own projects (since 7.48.00, 3g-d) are found through its registries, and since 7.93.00 (3g-d2) only
through them (``registry_step``); whether a run may trust them is the ``registries`` phase's (registries.py: the
backfill's marker and the gap check), which every run naming no workspace takes first.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Generator, Mapping
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from typing import Any, Final

from shared import usage_meter
from shared.company_personas import COMPANY_PERSONAS_CONTAINER
from shared.ingest_tables import table_view
from shared.platform_workspaces import LISTING_BY_ID_KEY, listing_ids_by_id_page
from shared.project_walk import (
    ID_PAGE,
    RegistryPage,
    StuckQuery,
    checked_ids,
    checked_key,
    registry_page,
)
from shared.retention import MALFORMED_ID_COUNTER
from shared.workspace_ids import is_workspace_id
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, scope_from_message, ws_table

#: How far the worker's clock may run ahead of the API's that stamps the listing rows.
SKEW: Final = timedelta(minutes=5)
#: The re-walk passes after the listing ends; a last one that still finds a newer stamp fails the job.
MAX_REWALKS: Final = 3
#: The rows one re-walk pass may walk, and carry for the next to skip.
MAX_MOVED: Final = 100
_CREATED_AT: Final = 'created_at'
#: A deployment cursor carried from 7.84.00 that found its rows by Scan says so (``found``: ``scan``): since 7.93.00
#: it starts its walk again from the top (every step is idempotent).
LEGACY_FOUND_SCAN: Final = 'scan'
_BAD_REWALK_STATE: Final = 'a carried listing pass is not one'


class ListingKeptMoving(RuntimeError):
    """The listing kept moving under the walk (``MAX_REWALKS``, ``MAX_MOVED``): the job fails, an admin reruns it."""


def utc_now() -> datetime:
    """The walks' wall clock (each phase takes it injected)."""
    return datetime.now(UTC)


@contextmanager
def inside(scope: WorkspaceScope | None) -> Generator[None]:
    """A step of a deployment-wide walk inside workspace ``scope`` (7.84.00, TENETS.md D8): its log lines and any
    Bedrock call are attributed to that workspace (shared/usage_meter.py ``attributed``), and after the step to what
    they were before (the deployment's, for the deployment's job). None (the deployment's own rows) changes nothing: a
    workspace's own job is attributed to it already (``message_scope``), and the deployment's job to the
    deployment."""
    if scope is None:
        yield
        return
    with usage_meter.attributed(scope.ws):
        yield


def checked_strings(carried: object, *, cap: int, pattern: re.Pattern[str], error: str) -> list[str]:
    """A carried or saved collection of strings (a list or a set, at most ``cap``, each matching ``pattern``), sorted;
    ValueError(``error``) otherwise: a malformed run state never reaches anything else."""
    if not isinstance(carried, list | set | frozenset) or len(carried) > cap:
        raise ValueError(error)
    if not all(isinstance(each, str) and pattern.fullmatch(each) for each in carried):
        raise ValueError(error)
    return sorted(carried)


def count(run: dict[str, Any], counter: str, n: int = 1) -> None:
    """Add ``n`` to an optional counter of the run (shared/retention.py ``ERASURE_OPTIONAL_COUNTERS``)."""
    if n:
        run[counter] = int(run.get(counter) or 0) + n


def named(run: Mapping[str, Any]) -> str | None:
    """The one workspace a job names, or None for the deployment's: None only when the run names none (no
    ``workspace_id``, or a null one); any other value that is not a workspace id fails the job (ValueError), never
    reads as the deployment's job, which walks the deployment's projects and every listed workspace."""
    value = run.get(WORKSPACE_FIELD)
    if value is not None and not is_workspace_id(value):
        raise ValueError('the job names a workspace id that is not one')
    return None if value is None else str(value)


def listing_start(now: datetime) -> dict[str, Any]:
    """The cursor of a walk over the platform's listing, before its first page, begun at ``now``: ``pass`` 0 is the
    listing's own pages; each re-walk pass reads the rows stamped from ``since``, sets ``pass_at`` (its own start,
    less ``SKEW``) at its first page, skips what the previous pass walked (``seen``), notes what the next must skip
    (``seen_next``) and whether it found a newer stamp (``newer``)."""
    return {'ws': [], 'listing': None, 'listing_done': False, 'at': {}, 'pass': 0, 'since': _iso(now - SKEW),
            'pass_at': None, 'seen': [], 'seen_next': [], 'newer': False}


def one_start(ws: str) -> dict[str, Any]:
    """The cursor of a walk over one workspace."""
    return {'ws': [ws], 'listing_done': True, 'at': {}}


#: The flag a walk's cursor carries once the deployment's own part is done (the projects walk, project_people.py, and
#: the participants', participants.py; a one-workspace job's cursor has none).
DEPLOYMENT_DONE: Final = 'deployment_done'
#: The part of a walk's cursor that walks the deployment's own rows first (the projects walk's, project_people.py, and
#: the boards', board_ballots.py and room_ballots.py).
DEPLOYMENT: Final = 'deployment'


def deployment_moved(here: Mapping[str, Any], moved: dict[str, Any] | None,
                     clock: Callable[[], datetime]) -> dict[str, Any]:
    """The cursor after one step of the deployment's own part: ``moved`` (its next part) as the cursor's
    ``DEPLOYMENT``; once it is walked (``moved`` None), the cursor without that part, the listing's start taken again
    (the deployment's walk's time is not the listing's window: ``listing_start``) and ``DEPLOYMENT_DONE``."""
    if moved is not None:
        return {**here, DEPLOYMENT: moved}
    rest = {name: value for name, value in here.items() if name != DEPLOYMENT}
    return {**rest, **listing_start(clock()), DEPLOYMENT_DONE: True}


def start(run: Mapping[str, Any], clock: Callable[[], datetime]) -> dict[str, Any]:
    """The first cursor of a walk of the run's workspaces: the one a job names (``one_start``), else the platform's
    listing, begun now (``listing_start``)."""
    only = named(run)
    return one_start(only) if only is not None else listing_start(clock())


def checked_page(run: Mapping[str, Any], here: Mapping[str, Any]) -> list[str]:
    """The carried page of workspace ids; for a job that names a workspace, only that one and never the listing
    (ValueError otherwise: a hand-over of a one-workspace job must not reach another workspace)."""
    page = checked_ids(here.get('ws'), is_workspace_id, 'ws')
    only = named(run)
    if only is not None and (any(ws != only for ws in page) or here.get('listing_done') is not True):
        raise ValueError('a one-workspace job carried another workspace')
    return page


def page_step(here: Mapping[str, Any], page: list[str], at: Any,
              step: Callable[[WorkspaceScope, Any], dict[str, Any] | None]) -> dict[str, Any]:
    """One ``step`` from ``at`` of the first workspace of the carried ``page`` (``checked_page``), inside it
    (``inside``), and the walk's next cursor: the rest of the page once that workspace is done (``step`` answered
    None), else the same workspace from where its step got to."""
    scope = scope_from_message({WORKSPACE_FIELD: page[0]})
    with inside(scope):
        moved = step(scope, at)
    return {**here, 'ws': page[1:], 'at': {}} if moved is None else {**here, 'at': moved}


def workspaces_walk(run: dict[str, Any], here: Mapping[str, Any], only: str | None, listing: Any,
                    clock: Callable[[], datetime], step: Callable[[WorkspaceScope, Any], dict[str, Any] | None],
                    finish: Callable[[], None], *, bad_state: str) -> dict[str, Any] | None:
    """One step of a walk's workspaces, once the deployment's own part is done (``DEPLOYMENT_DONE``; a job that names
    a workspace, ``only``, has no such part): ``step`` on the carried page's first workspace (``page_step``), the
    listing's next page once the page is empty, and ``finish()`` then None once the listing is done or there is no
    listing (``listing`` None). A deployment's cursor without that flag is refused (ValueError ``bad_state``)."""
    if only is None and here.get(DEPLOYMENT_DONE) is not True:
        raise ValueError(bad_state)
    page = checked_page(run, here)
    if page:
        return page_step(here, page, here.get('at') or {}, step)
    if here.get('listing_done') or listing is None:
        finish()
        return None
    return listing_page(run, listing, here, clock())


def projects_keys(scope: WorkspaceScope | None) -> tuple[str, str]:
    """The cursor's names for where the scope's list of projects is, and whether it is done: a workspace's registry
    (``registry``, ``registry_done``), the deployment's (``projects_from``, ``projects_done``)."""
    return ('registry', 'registry_done') if scope is not None else ('projects_from', 'projects_done')


def registry_step(projects_table: Any, run: dict[str, Any], scope: WorkspaceScope | None, at: Mapping[str, Any],
                  **starting: Any) -> dict[str, Any]:
    """The scope's next page of projects, as every walk reads it: a workspace's registry, or (``scope`` None, since
    7.48.00) the deployment's, ``PROJECT_IDS`` (shared/project_walk.py ``registry_page``); every project shaped like
    one, a deleted or half-deleted one too (its rows, or its kept ``META``, stay; its delete leaves its registry row), a
    malformed row counted (``project_ids_malformed``); ``starting``: the per-project part of the cursor as the page's
    first project starts."""
    following_key, done_key = projects_keys(scope)
    page: RegistryPage = registry_page(table_view(scope, projects_table) if scope is None
                                       else ws_table(scope, projects_table), scope, at.get(following_key))
    count(run, MALFORMED_ID_COUNTER, page.malformed)
    return {**at, following_key: page.following, done_key: page.following is None, 'ids': page.ids, **starting}


def library_step(at: Mapping[str, Any], **starting: Any) -> dict[str, Any]:
    """The scope's company persona library, which no registry or index lists, walked as a project last."""
    return {**at, 'ids': [COMPANY_PERSONAS_CONTAINER], 'library': True, **starting}


def listing_page(run: dict[str, Any], table: Any, here: Mapping[str, Any], now: datetime) -> dict[str, Any]:
    """The platform's next page of workspaces (one Query of ``WORKSPACES`` by id): the listing's own, or once it ended
    a re-walk pass's (the module docstring); their ids to walk; a row naming no workspace id counted
    (``project_ids_malformed``); a page answering with the key it started from fails the job (``StuckQuery``)."""
    start = _by_id_start(here.get('listing'))
    state = _pass_state(here)
    if state['pass'] == 0:
        rows, following = listing_ids_by_id_page(table, limit=ID_PAGE, start=start)
        _not_stuck(start, following)
        ids = [str(row['workspace_id']) for row in rows if is_workspace_id(row.get('workspace_id'))]
        count(run, MALFORMED_ID_COUNTER, len(rows) - len(ids))
        if following is not None:
            return {**here, 'ws': ids, 'listing': following, 'at': {}}
        return {**here, 'ws': ids, 'listing': None, 'at': {}, **_next_pass(1, str(state['since']), [])}
    return _rewalk_page(run, table, {**here, **state}, start, now)


def every_listed_workspace(listing: Any) -> list[WorkspaceScope]:
    """Every workspace the platform lists, in id order: the listing walked to its end in one go (one Query per 1 MB of
    listing rows), for a caller that holds no cursor (a board erasure's scopes, the ballots' move script)."""
    scopes: list[WorkspaceScope] = []
    start: Mapping[str, Any] | None = None
    while True:
        rows, start = listing_ids_by_id_page(listing, limit=None, start=start)
        scopes.extend(WorkspaceScope(str(row['workspace_id'])) for row in rows
                      if is_workspace_id(row.get('workspace_id')))
        if start is None:
            return scopes


def _by_id_start(carried: object) -> dict[str, Any] | None:
    """Where the listing's walk resumes: a key of the by-id index, or None (the top) for none or for a key the walk
    carried from before 8.00.00 W7b (the listing's own, which the index cannot resume from: every step is
    idempotent)."""
    start = checked_key(carried)
    return dict(start) if start and all(name in start for name in LISTING_BY_ID_KEY) else None


def _rewalk_page(run: dict[str, Any], table: Any, here: dict[str, Any], start: dict[str, Any] | None,
                 now: datetime) -> dict[str, Any]:
    """One page of a re-walk pass: the rows created from ``since``, in id order; at the pass's end the next pass,
    the walk's end, or past ``MAX_REWALKS`` the job fails."""
    pass_at = here['pass_at'] if start else _iso(now - SKEW)
    if pass_at is None:
        raise ValueError(_BAD_REWALK_STATE)  # a page after a pass's first carries when that pass began
    rows, following = listing_ids_by_id_page(table, limit=None, start=start, created_since=here['since'])
    _not_stuck(start, following)
    seen = {(ws, stamp) for ws, stamp in here['seen']}
    seen_next, newer, ids = list(here['seen_next']), bool(here['newer']), []
    for row in rows:
        ws, stamp = row.get(WORKSPACE_FIELD), _stamp(row)
        if not is_workspace_id(ws) or stamp is None:
            count(run, MALFORMED_ID_COUNTER)
            continue
        if (ws, stamp) not in seen:
            ids.append(ws)
            newer = newer or stamp >= pass_at
        if stamp >= pass_at:
            seen_next.append([ws, stamp])
    if len(ids) > MAX_MOVED or len(seen_next) > MAX_MOVED:
        raise ListingKeptMoving(f'More than {MAX_MOVED} workspaces were created while the erasure ran')
    page = {**here, 'ws': ids, 'at': {}, 'pass_at': pass_at, 'seen_next': seen_next, 'newer': newer}
    if following is not None:
        return {**page, 'listing': dict(following)}
    if not newer:
        return {**page, 'listing': None, 'listing_done': True}
    if here['pass'] >= MAX_REWALKS:
        raise ListingKeptMoving(f'The workspace listing kept growing through {MAX_REWALKS} passes of the erasure')
    return {**page, 'listing': None, **_next_pass(int(here['pass']) + 1, pass_at, seen_next)}


def _next_pass(number: int, since: str, seen: list[list[str]]) -> dict[str, Any]:
    return {'pass': number, 'since': since, 'pass_at': None, 'seen': seen, 'seen_next': [], 'newer': False}


def _not_stuck(start: Mapping[str, Any] | None, following: Mapping[str, Any] | None) -> None:
    if following is not None and start and dict(following) == dict(start):
        raise StuckQuery('the workspace listing answered with the key it started from')


def _stamp(row: Mapping[str, Any]) -> str | None:
    """The row's ``created_at`` (ISO-8601 in UTC, so they compare as text), None without one."""
    stamp = row.get(_CREATED_AT)
    return stamp if isinstance(stamp, str) and stamp else None


def _iso(at: datetime) -> str:
    return at.isoformat()


def _pass_state(here: Mapping[str, Any]) -> dict[str, Any]:
    """The carried re-walk state, checked (ValueError otherwise: the walk made it, so a bad one is a bug or tampering)."""
    number, since, pass_at, newer = here.get('pass'), here.get('since'), here.get('pass_at'), here.get('newer')
    if (not isinstance(number, int) or isinstance(number, bool) or not 0 <= number <= MAX_REWALKS
            or not isinstance(since, str) or not (pass_at is None or isinstance(pass_at, str))
            or not isinstance(newer, bool)):
        raise ValueError(_BAD_REWALK_STATE)
    return {'pass': number, 'since': since, 'pass_at': pass_at, 'newer': newer,
            'seen': _pairs(here.get('seen')), 'seen_next': _pairs(here.get('seen_next'))}


def _pairs(value: object) -> list[list[str]]:
    """A carried list of ``[workspace id, stamp]``, at most ``MAX_MOVED``."""
    if not isinstance(value, list) or len(value) > MAX_MOVED:
        raise ValueError(_BAD_REWALK_STATE)
    pairs = []
    for pair in value:
        if (not isinstance(pair, list) or len(pair) != 2 or not is_workspace_id(pair[0])
                or not isinstance(pair[1], str)):
            raise ValueError(_BAD_REWALK_STATE)
        pairs.append([pair[0], pair[1]])
    return pairs
