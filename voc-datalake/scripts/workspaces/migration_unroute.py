"""3h-M4, the hold's rollback: step 5's routes undone (docs/multi-workspace.md, "Rollback, the 30 days, the cleanup
and the discard"), the way back from a held cut-over (scripts/workspaces/migration_routes.py routes; M4's rollback,
scripts/workspaces/migrate_rollback.py, runs this under its hold of the migration lock, before it clears the mark).

**What is undone, and why it is safe to find by default's id.** Before the cut-over default is ``migrating`` and
entered by nobody, and through the hold the freeze refuses every write (M3-2's 503s), so every row below that names
default was written so by the routes, and its record (``MIGRATION#serving#{route}#…``, its keyed digests) holds it.
Each such row's digest is checked against its route's record first: one not recorded refuses by name, nothing
written (the hold changed nothing a route recorded, or the rollback stops). A route a cut-over stopped inside, or never
reached, is undone as far as its pages' records go: a walk puts each page's record even when the page stops. Then each
route is undone, each write conditional on the row still naming default:

- ``tokens``: each API token and MCP grant naming default loses ``workspace`` (``REMOVE``): the deployment's again
  (shared/mcp_global_tokens.py reads an absent one as the deployment's, as before the route). The hold leaves a
  token's and a grant's revoke open (shared/deployment_freeze_routes.py ``REMOVES_ACCESS``), which sets
  ``revoked_at``, a routing field: a row naming default whose digest is not recorded but which holds ``revoked_at``
  and whose digest without it is recorded is that revoke (7.603.00, piece 5c-1), undone as any other and counted
  ``revoked_in_hold``; its ``revoked_at`` stays, so the access stays removed. Anything else unrecorded refuses;
- ``participant-tokens``: each participant token's row naming default loses ``workspace_id`` (``REMOVE``): the
  deployment's again (shared/participants_asks.py ``token_workspace`` reads an absent one so), its digest checked
  against the route's record first. A token row gone since (an erasure in default released it, 7.480.00's
  ``release_token``) is not read: nothing to undo. Default's index rows of the tokens (``WS#{d}#PARTICIPANTS`` /
  ``TOKEN#{sha}``) are left: an index row whose token names another scope releases nothing (its condition), and
  default's discard drops them with the index;
- ``voice-sessions``: each voice session row of a pointer of default's that names default loses ``workspace_id``,
  only while its ``project_id`` is the pointer's: otherwise default's later discard would release the deployment's
  live session, and the session would resolve to a workspace nobody can enter (the rollback's answer of 2026-12-10);
- ``deleted-projects``: left. The route marked default's own registry rows, the copy's; the mark is true (the
  deployment project is deleted), and a discard removes the registry anyway;
- ``forms``: each of default's forms' lookup rows naming default is deleted (only while it names default), so a
  public submission reaches the deployment again;
- ``plugins``: nothing (the route writes no row: M2 enabled default's, the copy's own);
- ``review-links``: each deployment link row that is default's routing row is put back from the row the route saved
  (``WS#{d}`` / ``MIGRATION#docshare#{id}``), only while it still routes to default. **No erased address is written
  back** (decided 2026-12-10): through the hold an erasure by email reaches default's copy of the link
  (``WS#{d}#DOCSHARE#{id}``, addition 1), not the saved row. The route saved the link only when the copy equalled it,
  so the fields an erasure judges on a link (``ERASED_LINK_FIELDS``: its audience, its creator's and revoker's names,
  ``revoked``) are compared: equal, the saved row goes back as it is; different, the copy's are taken, but only when
  an erasure's own record of de-identifying that copy is there, its attempt or its outcome (jobs/retention/
  project_people.py's ``AUDIT#tombstone#workspace_projects`` / ``{d}#link#{project}#{digest of the id}#{job}``, and
  ``…#done``), else the rollback refuses (``link_copy_changed``); no copy refuses too (``link_copy_missing``), but
  for a routing row past its ``ttl`` whose copy voc-projects' TTL swept (``ttl_passed``): counted ``expired`` and
  left to expire, with nothing to put back. An
  erasure of one workspace takes no migration lock, so it may change the copy while the rollback runs: each link goes
  back in one transaction that also checks the copy's fields as read, and refuses (``link_changed``) when they
  moved; the rerun takes the copy's new fields. The saved rows themselves are dropped after (migration_routes.py
  ``drop_saved_links``, the rollback's).
- What tells a routed row from one that named default already: nothing does, and nothing needs to. Only the routes
  write default's id on these rows before the cut-over opens writes (default is entered by nobody), so both are the
  routes' own.

``unroute`` walks every route twice: a check of every row first (``apply`` False: counts, the digests, the saved
rows, the erasure records; nothing written), then the writes. A write that finds its row changed stops the route by
name (``*_changed``), what it undid before kept: a rerun finds those rows the deployment's already and goes on.
Every page renews the hold (``guard``). The report holds counts and codes only: never a token, an address or a link's
id.
"""
from __future__ import annotations

import sys
import time
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Final

# migration_routes.py, beside this module (shared.* through the entry script's script_paths)
sys.path.insert(0, str(Path(__file__).resolve().parent))

import migration_routes as routes
from botocore.exceptions import ClientError
from migration_people import FORM_SK_PREFIX, ROUTABLE_FORM_ID

from shared.aws import cancelled_by_condition, is_conditional_check_failure
from shared.mcp_global_tokens import GLOBAL_TOKEN_PK, WORKSPACE_ATTRIBUTE
from shared.onboarding import FEEDBACK_FORM_PK
from shared.plans_store import PLAN_PK_PREFIX
from shared.project_keys import project_pk, project_registry_pk, review_link_registry_pk
from shared.review_share_audience import (
    ROUTE_WORKSPACE_FIELD,
    is_stored_share_id,
    link_digest,
    share_key,
    workspace_link_key,
)
from shared.voice_sessions import SESSION_PREFIX, session_key
from shared.workspace_ids import WORKSPACE_FIELD
from shared.workspace_routing import lookup_key
from shared.ws_repo import WorkspaceScope

#: The routes this undoes, in the order it undoes them (the opening's ``ROUTES`` but the two it leaves).
UNDONE: Final = (routes.ROUTE_TOKENS, routes.ROUTE_PARTICIPANT_TOKENS, routes.ROUTE_PLANS, routes.ROUTE_VOICE_SESSIONS,
                  routes.ROUTE_FORMS, routes.ROUTE_REVIEW_LINKS)
#: The two it leaves, and why (the module docstring).
LEFT: Final = (routes.ROUTE_DELETED_PROJECTS, routes.ROUTE_PLUGINS)
#: The fields an erasure by email rewrites on a link (jobs/retention/project_people.py ``ROW_ATTRIBUTES['link']``).
ERASED_LINK_FIELDS: Final = ('audience', 'created_by_name', 'revoked_by', 'revoked')
#: The erasure's records of a workspace's project rows (project_people.py ``STORE_PROJECTS``); a link's ref keeps its
#: digest (``link_digest``: never the id, the secret its URL carries).
DEIDENTIFIED_PK: Final = 'AUDIT#tombstone#workspace_projects'
#: The refusals of the check, and of the writes.
NOT_RECORDED: Final = 'serving_row_not_recorded'
SAVED_LINK_MISSING: Final = 'saved_link_missing'
LINK_COPY_CHANGED: Final = 'link_copy_changed'
LINK_COPY_MISSING: Final = 'link_copy_missing'
TOKEN_CHANGED: Final = routes.CHANGED_SINCE_READ
PARTICIPANT_ROW_CHANGED: Final = routes.PARTICIPANT_ROW_CHANGED
SESSION_CHANGED: Final = routes.SESSION_CHANGED
LOOKUP_CHANGED: Final = routes.LOOKUP_CHANGED
LINK_CHANGED: Final = routes.LINK_CHANGED

Row = dict[str, Any]


@dataclass(frozen=True)
class Store:
    """What the undo reads (the routes' own store) and writes (``dynamodb_store``; a test's fakes otherwise)."""

    routes: routes.Store
    #: In a family table, ``attribute`` removed from the row at ``key`` only while it holds ``value`` and each keyword's
    #: value: False when the condition failed.
    remove_if: Callable[..., bool]
    #: A voc-workspaces row deleted only while ``attribute`` holds ``value``: False when it does not (or is gone).
    delete_control_if: Callable[[dict[str, str], str, str], bool]
    #: A link put back (``LinkBack``), in one transaction: its row put over the routing row only while that row's
    #: ``attribute`` holds ``value``, and default's copy checked to hold each erasure-judged field as read (an erasure
    #: by email of one workspace takes no migration lock, so it can change the copy meanwhile): False when either
    #: condition failed.
    put_back: Callable[[LinkBack], bool]
    #: Whether an erasure's record of de-identifying the row whose ref starts so is there, its attempt
    #: (``deidentifying``) or its outcome (``#done``): keys only.
    deidentified: Callable[[str], bool]


@dataclass(frozen=True)
class LinkBack:
    """A link put back: the table, the row, the routing row's attribute and the value it must still hold, and
    default's copy's key with the erasure-judged fields it must still hold (absent ones absent)."""

    table: str
    item: Mapping[str, Any]
    attribute: str
    value: str
    copy_key: Mapping[str, str]
    copy_fields: Mapping[str, Any]


@dataclass(frozen=True)
class Walk:
    """One undo's run: the store, default, the migration key, whether it writes, its guard and page cap."""

    store: Store
    ws: str
    key: bytes
    apply: bool
    guard: Callable[[], None]
    max_pages: int
    #: The undo's clock (epoch seconds): a link past its ``ttl`` whose copy the TTL swept is an expiry.
    now: Callable[[], float] = time.time
    #: The participant tokens' Scan's own cap (its pages count every row of voc-participants; migration_wiring.py
    #: ``scan_pages``); every other route keeps ``max_pages``.
    scan_pages: int = routes.MAX_PAGES


def _no_guard() -> None:
    return None


def recorded_digests(store: routes.Store, ws: str, route: str, max_pages: int) -> frozenset[str]:
    """Every digest step 5's ``route`` recorded for default, from each of its pages whatever its closing record says,
    step 7's carry records left out (migration_routes.py ``CARRY_INFIX``: a revoke is judged from step 5's own digests,
    ``revoked_in_hold``, so no carry vouches for a row): a walk puts each page's record even when the page stops
    partway (migration_routes.py ``_walk``'s ``finally``), so a route a cut-over stopped inside, or never reached, is
    undone as far as it went (a row naming default with no digest still refuses)."""
    prefix = f'{routes.SERVING_SK_PREFIX}{route}#'
    carries = f'{prefix}{routes.CARRY_INFIX}'
    digests: set[str] = set()
    cursor: routes.Cursor = None
    for _page in range(max_pages):
        rows, cursor = store.query_control(f'WS#{ws}', prefix, ('pk', 'sk', 'digests'), cursor)
        digests.update(digest for row in rows if 'digests' in row and not str(row['sk']).startswith(carries)
                       for digest in routes.unpacked_digests(row))
        if cursor is None:
            return frozenset(digests)
    raise routes.RouteStopped(routes.PAGE_CAP_REACHED)


def _pages(walk: Walk, read: Callable[[routes.Cursor], tuple[list[Row], routes.Cursor]],
           each: Callable[[list[Row]], None]) -> None:
    """Every page ``read`` gives, ``guard`` before each, ``each`` handed it; RouteStopped past the page cap."""
    cursor: routes.Cursor = None
    for _page in range(walk.max_pages):
        walk.guard()
        rows, cursor = read(cursor)
        each(rows)
        if cursor is None:
            return
    raise routes.RouteStopped(routes.PAGE_CAP_REACHED)


def _recorded(walk: Walk, recorded: frozenset[str], row: Mapping[str, Any], fields: tuple[str, ...]) -> None:
    """RouteStopped by ``serving_row_not_recorded`` when ``row``'s digest is not among its route's record."""
    if routes.serving_digest(walk.key, row, fields) not in recorded:
        raise routes.RouteStopped(NOT_RECORDED)


def _undone(write: Callable[[], bool], changed: str) -> None:
    """A conditional write sent: RouteStopped by ``changed`` when its condition failed."""
    if not write():
        raise routes.RouteStopped(changed)


def revoked_in_hold(key: bytes, recorded: frozenset[str], row: Mapping[str, Any]) -> bool:
    """Whether a token row step 5's record does not hold is a revoke since: it holds ``revoked_at``, and its digest
    without it is recorded (the module docstring; migration_routes.py ``digest_before_revoke``, the last check's
    rule too)."""
    return routes.digest_before_revoke(key, row) in recorded


def unroute_tokens(walk: Walk, counts: dict[str, int]) -> None:
    """Each token naming default: checked against the record (a revoke since accepted, ``revoked_in_hold``), then
    (applied) its ``workspace`` removed."""
    recorded = recorded_digests(walk.store.routes, walk.ws, routes.ROUTE_TOKENS, walk.max_pages)

    def page(rows: list[Row]) -> None:
        for row in rows:
            counts['read'] += 1
            if row.get(WORKSPACE_ATTRIBUTE) != walk.ws:
                continue
            if routes.serving_digest(walk.key, row, routes.TOKEN_ROUTING_FIELDS) not in recorded:
                if not revoked_in_hold(walk.key, recorded, row):
                    raise routes.RouteStopped(NOT_RECORDED)
                counts['revoked_in_hold'] += 1
            counts['unrouted'] += 1
            if walk.apply:
                key = {'pk': str(row['pk']), 'sk': str(row['sk'])}
                _undone(lambda key=key: walk.store.remove_if(routes.TOKENS_TABLE, key, WORKSPACE_ATTRIBUTE, walk.ws),
                        TOKEN_CHANGED)

    _pages(walk, lambda cursor: walk.store.routes.query_page(
        routes.TOKENS_TABLE, GLOBAL_TOKEN_PK, routes.TOKEN_SK_PREFIX, routes.TOKEN_ROUTING_FIELDS, cursor), page)


def unroute_participant_tokens(walk: Walk, counts: dict[str, int]) -> None:
    """Each participant token's row naming default: checked against the route's record, then (applied) its
    ``workspace_id`` removed."""
    # one record page a Scan page: its own cap, as the Scan's
    recorded = recorded_digests(walk.store.routes, walk.ws, routes.ROUTE_PARTICIPANT_TOKENS, walk.scan_pages)

    def page(rows: list[Row]) -> None:
        for row in rows:
            counts['read'] += 1
            if row.get(WORKSPACE_FIELD) != walk.ws:
                continue   # the deployment's again, or a workspace's own token: left as it is
            _recorded(walk, recorded, row, routes.PARTICIPANT_TOKEN_ROUTING_FIELDS)
            counts['unrouted'] += 1
            if walk.apply:
                key = {'pk': str(row['pk']), 'sk': str(row['sk'])}
                _undone(lambda key=key: walk.store.remove_if(routes.PARTICIPANTS_TABLE, key, WORKSPACE_FIELD,
                                                             walk.ws), PARTICIPANT_ROW_CHANGED)

    _pages(replace(walk, max_pages=walk.scan_pages), lambda cursor: walk.store.routes.scan_page(
        routes.PARTICIPANTS_TABLE, routes.PARTICIPANT_TOKENS_HEAD, routes.PARTICIPANT_TOKEN_ROUTING_FIELDS, cursor),
        page)


def unroute_plans(walk: Walk, counts: dict[str, int]) -> None:
    """(8.00.00) Each plan's ``META`` naming default: checked against the route's record, then (applied) its
    ``workspace_id`` removed, the deployment's plan again (its row in default's registry goes with default)."""
    recorded = recorded_digests(walk.store.routes, walk.ws, routes.ROUTE_PLANS, walk.scan_pages)

    def page(rows: list[Row]) -> None:
        for row in rows:
            if row.get('sk') != routes.PLAN_META_SK:
                continue
            counts['read'] += 1
            if row.get(WORKSPACE_FIELD) != walk.ws:
                continue   # the deployment's again, or another workspace's plan: left as it is
            _recorded(walk, recorded, row, routes.PLAN_ROUTING_FIELDS)
            counts['unrouted'] += 1
            if walk.apply:
                key = {'pk': str(row['pk']), 'sk': routes.PLAN_META_SK}
                _undone(lambda key=key: walk.store.remove_if(routes.AGENTS_TABLE, key, WORKSPACE_FIELD, walk.ws),
                        routes.PLAN_ROW_CHANGED)

    _pages(replace(walk, max_pages=walk.scan_pages), lambda cursor: walk.store.routes.scan_page(
        routes.AGENTS_TABLE, PLAN_PK_PREFIX, routes.PLAN_ROUTING_FIELDS, cursor), page)


def _registry(walk: Walk, pk: str) -> Callable[[routes.Cursor], tuple[list[Row], routes.Cursor]]:
    return lambda cursor: walk.store.routes.query_page(routes.PROJECTS_TABLE, pk, '', ('pk', 'sk'), cursor)


def unroute_voice_sessions(walk: Walk, counts: dict[str, int]) -> None:
    """Each session a pointer of default's names, naming default: its project the pointer's (else
    ``session_project_differs``), checked against the record, then (applied) its ``workspace_id`` removed."""
    recorded = recorded_digests(walk.store.routes, walk.ws, routes.ROUTE_VOICE_SESSIONS, walk.max_pages)
    scope = WorkspaceScope(walk.ws)

    def project_page(projects: list[Row]) -> None:
        for registry_row in projects:
            project = str(registry_row['sk'])
            _pages(walk, lambda cursor, project=project: walk.store.routes.query_page(
                routes.PROJECTS_TABLE, project_pk(project, workspace=scope), SESSION_PREFIX, ('pk', 'sk'), cursor),
                lambda pointers, project=project: _sessions(walk, recorded, project, pointers, counts))

    _pages(walk, _registry(walk, project_registry_pk(workspace=scope)), project_page)


def _sessions(walk: Walk, recorded: frozenset[str], project: str, pointers: Iterable[Row],
              counts: dict[str, int]) -> None:
    for pointer in pointers:
        key = session_key(str(pointer['sk']).removeprefix(SESSION_PREFIX))
        row = walk.store.routes.read_row(routes.PROJECTS_TABLE, key, routes.SESSION_ROUTING_FIELDS)
        counts['read'] += 1
        if row is None or row.get(WORKSPACE_FIELD) != walk.ws:
            continue   # gone (saved as a document), the deployment's again, or another workspace's: left as it is
        if row.get('project_id') != project:
            raise routes.RouteStopped(routes.SESSION_PROJECT_DIFFERS)
        _recorded(walk, recorded, row, routes.SESSION_ROUTING_FIELDS)
        counts['unrouted'] += 1
        if walk.apply:
            _undone(lambda key=key: walk.store.remove_if(routes.PROJECTS_TABLE, key, WORKSPACE_FIELD, walk.ws,
                                                         project_id=project), SESSION_CHANGED)


def unroute_forms(walk: Walk, counts: dict[str, int]) -> None:
    """Each of default's routable forms whose lookup names default: checked against the record, then (applied) the
    lookup deleted."""
    recorded = recorded_digests(walk.store.routes, walk.ws, routes.ROUTE_FORMS, walk.max_pages)

    def page(rows: list[Row]) -> None:
        for row in rows:
            form = str(row['sk']).removeprefix(FORM_SK_PREFIX)
            counts['read'] += 1
            if not ROUTABLE_FORM_ID.fullmatch(form):
                continue   # never given a lookup (the route's ``unroutable`` and ``pin_forms``)
            lookup = walk.store.routes.read_control(lookup_key(form), routes.LOOKUP_ROUTING_FIELDS)
            if lookup is None or lookup.get(WORKSPACE_FIELD) != walk.ws:
                continue
            _recorded(walk, recorded, lookup, routes.LOOKUP_ROUTING_FIELDS)
            counts['unrouted'] += 1
            if walk.apply:
                _undone(lambda form=form: walk.store.delete_control_if(lookup_key(form), WORKSPACE_FIELD, walk.ws),
                        LOOKUP_CHANGED)

    _pages(walk, lambda cursor: walk.store.routes.query_page(
        routes.AGGREGATES_TABLE, WorkspaceScope(walk.ws).key(FEEDBACK_FORM_PK), FORM_SK_PREFIX, ('pk', 'sk'), cursor),
        page)


def unroute_review_links(walk: Walk, counts: dict[str, int]) -> None:
    """Each deployment link row that routes to default: checked against the record, its saved row there (else
    ``saved_link_missing``), what goes back worked out (``restored_link``), then (applied) put back over the routing
    row. A routing row past its ``ttl`` whose copy voc-projects' TTL already swept is an expired link: counted
    ``expired`` and left for the sweep, nothing put back."""
    recorded = recorded_digests(walk.store.routes, walk.ws, routes.ROUTE_REVIEW_LINKS, walk.max_pages)

    def page(rows: list[Row]) -> None:
        for registry_row in rows:
            share = str(registry_row['sk'])
            if not is_stored_share_id(share):
                raise routes.RouteStopped(routes.REGISTRY_ROW_MALFORMED)
            counts['read'] += 1
            routing = walk.store.routes.read_full(routes.PROJECTS_TABLE, share_key(share))
            if routing is None or routing.get(ROUTE_WORKSPACE_FIELD) != walk.ws:
                continue
            _recorded(walk, recorded, routing, routes.LINK_ROUTING_FIELDS)
            if routes.ttl_passed(routing, walk.now()) and walk.store.routes.read_full(
                    routes.PROJECTS_TABLE, workspace_link_key(share, walk.ws)) is None:
                counts['expired'] += 1  # its copy swept: nothing to put back, left to expire
                continue
            back = restored_link(walk, share)
            counts['unrouted'] += 1
            if back.get('scrubbed'):
                counts['erased_kept_out'] += 1
            if walk.apply:
                # One transaction: the copy checked as read, so an erasure that changes it meanwhile refuses this
                # write rather than see its address written back (the next run takes the copy's new fields).
                _undone(lambda back=back, share=share: walk.store.put_back(LinkBack(
                    table=routes.PROJECTS_TABLE, item=back['link'], attribute=ROUTE_WORKSPACE_FIELD, value=walk.ws,
                    copy_key=workspace_link_key(share, walk.ws), copy_fields=back['copy_fields'])), LINK_CHANGED)

    _pages(walk, _registry(walk, review_link_registry_pk(workspace=WorkspaceScope(walk.ws))), page)


def restored_link(walk: Walk, share: str) -> dict[str, Any]:
    """The deployment row ``share`` goes back as (``link``), whether an erasure's change was carried into it
    (``scrubbed``), and the erasure-judged fields default's copy held as read (``copy_fields``, the put-back's
    condition): the saved row, those fields taken from the copy where they differ, which needs an erasure's own record
    of de-identifying that copy (else ``link_copy_changed``). No copy refuses (``link_copy_missing``): nothing would
    say what an erasure left."""
    saved_key = {'pk': f'WS#{walk.ws}', 'sk': f'{routes.SAVED_LINK_SK_PREFIX}{share}'}
    saved = walk.store.routes.read_control(saved_key, ('pk', 'sk', routes.SAVED_LINK_ATTRIBUTE))
    link = (saved or {}).get(routes.SAVED_LINK_ATTRIBUTE)
    if not isinstance(link, Mapping):
        raise routes.RouteStopped(SAVED_LINK_MISSING)
    copy = walk.store.routes.read_full(routes.PROJECTS_TABLE, workspace_link_key(share, walk.ws))
    if copy is None:
        raise routes.RouteStopped(LINK_COPY_MISSING)
    held = {name: copy[name] for name in ERASED_LINK_FIELDS if name in copy}
    if all(copy.get(name) == link.get(name) for name in ERASED_LINK_FIELDS):
        return {'link': dict(link), 'scrubbed': False, 'copy_fields': held}
    # the erasure keys its record on the copy's own project id and the link's digest, the same for both stored shapes
    # (project_people.py ``_link_step``, shared/review_share_audience.py ``link_digest``)
    ref = f"{walk.ws}#link#{copy.get('project_id') or '-'}#{link_digest(share)}#"
    if not walk.store.deidentified(ref):
        raise routes.RouteStopped(LINK_COPY_CHANGED)
    back = {name: value for name, value in link.items() if name not in ERASED_LINK_FIELDS}
    back.update(held)
    return {'link': back, 'scrubbed': True, 'copy_fields': held}


#: Each undone route's walk, by its name.
UNROUTES: Final[Mapping[str, Callable[[Walk, dict[str, int]], None]]] = {
    routes.ROUTE_TOKENS: unroute_tokens, routes.ROUTE_PARTICIPANT_TOKENS: unroute_participant_tokens,
    routes.ROUTE_PLANS: unroute_plans,
    routes.ROUTE_VOICE_SESSIONS: unroute_voice_sessions,
    routes.ROUTE_FORMS: unroute_forms, routes.ROUTE_REVIEW_LINKS: unroute_review_links}


def unroute_one(walk: Walk, route: str) -> dict[str, Any]:
    """One route's undo (``UNROUTES``) into its report: ``ready`` with its counts, or ``stopped`` with its reason."""
    counts = {'read': 0, 'unrouted': 0,
              **({'erased_kept_out': 0, 'expired': 0} if route == routes.ROUTE_REVIEW_LINKS else {}),
              **({'revoked_in_hold': 0} if route == routes.ROUTE_TOKENS else {})}
    try:
        UNROUTES[route](walk, counts)
    except routes.RouteStopped as stopped:
        return {'route': route, 'status': 'stopped', 'reason': stopped.reason, **counts}
    return {'route': route, 'status': 'ready', 'outcome': 'unrouted' if walk.apply else 'would_unroute', **counts}


def unroute(store: Store, ws: str, key: bytes, *, apply: bool, guard: Callable[[], None] = _no_guard,
            max_pages: int = routes.MAX_PAGES, now: Callable[[], float] = time.time,
            scan_pages: int = routes.MAX_PAGES) -> dict[str, Any]:
    """Step 5's routes undone (the module docstring): every route checked (nothing written), then, with ``apply``,
    every route undone in ``UNDONE``'s order. Ready, each route's counts by name; else stopped at the first route that
    stopped (``stopped_at``), its reason, and the counts of the routes its pass finished before it (``checked``: the
    check pass, nothing written; else the writes', the routes it wrote): never a check's counts for a route the
    writes did not reach."""
    done: dict[str, Any] = {}
    for applying in ((False, True) if apply else (False,)):
        done = {}   # each pass reports its own routes only
        walk = Walk(store, ws, key, applying, guard, max_pages, now, scan_pages)
        for route in UNDONE:
            report = unroute_one(walk, route)
            if report['status'] != 'ready':
                return {'status': 'stopped', 'reason': report['reason'], 'stopped_at': route,
                        'checked': not applying, 'routes': done}
            done[route] = {name: value for name, value in report.items() if name not in ('route', 'status')}
    return {'status': 'ready', 'outcome': 'unrouted' if apply else 'would_unroute', 'routes': done,
            'left': list(LEFT)}


def _conditional(send: Callable[[], Any]) -> bool:
    """A conditional write, alone or a transaction: True when sent, False when a condition failed (a transaction
    cancelled by one); any other error raises."""
    try:
        send()
    except ClientError as error:
        if is_conditional_check_failure(error) or cancelled_by_condition(error, 0) or cancelled_by_condition(error, 1):
            return False
        raise
    return True


def link_back_items(back: LinkBack, table_name: str) -> list[dict[str, Any]]:
    """The put-back's two entries, in the resource client's plain values: the link put over the routing row while it
    routes to default, and default's copy checked to hold each erasure-judged field as read (an absent one absent)."""
    names = {f'#c{index}': name for index, name in enumerate(ERASED_LINK_FIELDS)}
    held = {f':c{index}': back.copy_fields[name] for index, name in enumerate(ERASED_LINK_FIELDS)
            if name in back.copy_fields}
    copy_condition = ' AND '.join(
        f'#c{index} = :c{index}' if name in back.copy_fields else f'attribute_not_exists(#c{index})'
        for index, name in enumerate(ERASED_LINK_FIELDS))
    return [
        {'Put': {'TableName': table_name, 'Item': dict(back.item), 'ConditionExpression': '#attribute = :value',
                 'ExpressionAttributeNames': {'#attribute': back.attribute},
                 'ExpressionAttributeValues': {':value': back.value}}},
        {'ConditionCheck': {'TableName': table_name, 'Key': dict(back.copy_key),
                            'ConditionExpression': f'attribute_exists(pk) AND {copy_condition}',
                            'ExpressionAttributeNames': names,
                            **({'ExpressionAttributeValues': held} if held else {})}},
    ]


def dynamodb_store(resource: Any, tables: Mapping[str, str], workspaces_table: str, *,
                   page_rows: int = routes.PAGE_ROWS) -> Store:
    """The undo's store over boto3 (``tables`` as the routes' own ``dynamodb_store`` takes them), the aggregates
    table holding the erasure's records."""
    workspaces = resource.Table(workspaces_table)

    def remove_if(table: str, key: dict[str, str], attribute: str, value: str, **expect: str) -> bool:
        # every attribute the condition holds, by its alias: the one removed first, then each one kept as read
        held = {'a0': (attribute, value), **{f'a{index}': pair for index, pair in enumerate(expect.items(), start=1)}}
        return _conditional(lambda: resource.Table(tables[table]).update_item(
            Key=key, UpdateExpression='REMOVE #a0', ConditionExpression=' AND '.join(f'#{a} = :{a}' for a in held),
            ExpressionAttributeNames={f'#{a}': name for a, (name, _value) in held.items()},
            ExpressionAttributeValues={f':{a}': kept for a, (_name, kept) in held.items()}))

    def delete_control_if(key: dict[str, str], attribute: str, value: str) -> bool:
        return _conditional(lambda: workspaces.delete_item(
            Key=key, ConditionExpression='#attribute = :value', ExpressionAttributeNames={'#attribute': attribute},
            ExpressionAttributeValues={':value': value}))

    def put_back(back: LinkBack) -> bool:
        return _conditional(lambda: resource.meta.client.transact_write_items(TransactItems=link_back_items(
            back, tables[back.table])))

    def deidentified(ref: str) -> bool:
        # any record under the ref: the attempt is written before the write, the outcome after it, and an erasure cut
        # between the two leaves the attempt only (project_people.py ``_erase_row``); the copy's values are what go back
        rows, _cursor = routes_store.query_page(routes.AGGREGATES_TABLE, DEIDENTIFIED_PK, ref, (), None)
        return bool(rows)

    routes_store = routes.dynamodb_store(resource, tables, workspaces_table, page_rows=page_rows)
    return Store(routes=routes_store, remove_if=remove_if, delete_control_if=delete_control_if, put_back=put_back,
                 deidentified=deidentified)
