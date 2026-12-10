"""B5, the feedback boards (docs/multi-workspace.md, the row families' "Feedback boards"): the rules of the
``feature-boards`` copy step that the generic engine (migration_copy.py) does not hold. The step is
scripts/workspaces/migrate_copy.py's; this module holds the decisions.

- **The rows** (voc-feature-requests, the family ``feedback_boards``; shared/feature_boards_store.py,
  shared/feature_requests_store.py): each board ``BOARD#{id}`` / ``META`` (listed: ``gsi1pk`` ``BOARDS``, ``gsi1sk``
  its lower-cased name), its slug's guard ``SLUG#{slug}`` / ``BOARD``, the seed marker ``BOARDS#SEEDED`` / ``META``,
  and each request's partition ``FR#{id}``: its ``META`` (listed: ``gsi1pk`` ``FRS``, ``gsi1sk`` its time and id), its
  +1s ``SUP#{id}`` and its kept enrichments ``ENRICH#{at}#{sha}``. Each moves to ``WS#{d}#…`` with every attribute as
  it is (``boards_item``): the ids stay, so a board's link by id or slug, a request's id and the requests filed before
  boards (no ``board_id``: the seeded board's) read in default as they do in the deployment; the engine puts
  ``gsi1pk`` under default's prefix (``WS#{d}#BOARDS``, ``WS#{d}#FRS``: migration_copy.py
  ``TABLE_PARTITION_ATTRIBUTES``), ``gsi1sk`` is kept. Every copy is held to the key default's own stores build
  (``board_key``, ``slug_key``, ``seeded_marker_key``, ``request_key``, ``boards_partition``, ``requests_partition``
  with default's scope), so default's readers find exactly what they would have written.
- **Not copied:** the ``anyone`` boards' rate counters (``RATE#{board}#{hash}#{day}`` / ``COUNT``: a hash of a
  poster's address and a count, two days' ``ttl``, shared/feature_boards_limits.py) are a family of their own,
  ``feedback_board_rates`` (``ttl``), left to expire in the deployment, as the forms step leaves its short-lived rows.
  The boards' sign-up row (voc-participants ``SETTINGS`` / ``board_audience``) is derived, never copied (below).
- **Reached with no listing row of the step's own:** default's hard delete sweeps the family
  (jobs/workspace_delete/sweeps.py ``feedback_boards``, ``_board_partitions``): every board default's listing
  ``WS#{d}#BOARDS`` names and each one's slug guard (by the board's ``slug``), the seed marker, and every request
  partition default's listing ``WS#{d}#FRS`` names, whole (its META, +1s and enrichments). The erasure by email walks
  default's ``WS#{d}#FRS`` and each listed request's partition (jobs/retention/boards.py ``workspace_page``). The copies
  carry those listings themselves (their ``gsi1pk``), so no extra row is listed; what neither listing would reach is
  refused instead (``rows_reachable``): a request's rows whose ``META`` the deployment does not hold, and a slug guard
  whose board does not name its slug.
- **Refused before any write** (``boards_item``, then the page guard ``rows_reachable``; in the dry run too): a row form
  the family does not have (``unknown_board_row``: a board id, slug or request id not shaped as the stores make one, a
  sort key no store writes there); an index attribute other than ``gsi1pk`` / ``gsi1sk``, or either on a row the
  stores never list (``index_not_placed``: a slug guard, the marker, a +1, an enrichment); a ``META`` not in its own
  listing (``not_its_listing``: a board's ``gsi1pk`` not ``BOARDS``, a request's not ``FRS``, either without its
  ``gsi1sk``: an unlisted one no reader, delete or erasure finds); a row whose id attribute is not its key's
  (``board_row_id_mismatch``: a board's ``board_id``, a request's ``request_id``, a +1's ``request_id`` or
  ``support_id`` when it has them); and the two the guard reads for (``orphan_request_rows``, ``orphan_slug_guard``: the
  operator removes such rows in the deployment first; the report names the row, ``row``: its ``pk`` and ``sk``).
- **Default's board audience, rebuilt after the copy** (``rebuild_audience``, ``--apply`` only, once the walk ended:
  no other step writes a derived row after its copy, so this is the step's own final action, idempotent): default's
  ``WS#{d}#SETTINGS`` / ``board_audience`` is built by shared/feature_boards_audience.py ``derived_row`` (the
  non-archived boards' union) and written by its ``write_derived_row``; without it the board pool's sign-up admits no
  one by default's boards (auth/board_triggers.py). Which boards: the ids the deployment's own listing gives
  (``list_boards`` in the deployment's scope, long settled), each one's copy in default read by key, strongly
  consistent (``board_key`` in default's scope): never default's listing index, which right after M3's delta put a
  board's copy again may still hold its older version (an ``anyone`` board since narrowed or archived) and so widen
  the row. A listed board with no copy yet (made in the deployment after the walk, which a rerun never walks again)
  is left out of the row, which is still built from the others, and named in the report (``boards_without_copy``, its
  ids): leaving a board out only narrows who may sign up; M3's delta copies it and rebuilds the row with it. A row
  equal to the one there is not written again (``unchanged``); a deployment with no board (never seeded) gets none
  (``no_boards``), as a workspace with no board has none; a union past the row's bounds refuses
  (``board_audience_unbuilt``), the copies kept and no row written; the dry run refuses it too, after its walk, over
  the deployment's own boards read the same way (``buildable``). What holds: every board in the row is a copy as
  default holds it now, so the row admits no one default's boards do not. What can still only narrow it: a board
  with no copy yet (above), and one created in the deployment just before the run and not yet in its listing (left
  out, as one deleted in the deployment since its copy is; M3's delta and the next board save in default write the
  row again).
- **The migration's markers in the boards' views:** each copy carries the engine's ``migrated_from`` and
  ``migrated_at`` (every step's copies do), and shared/engagement_common.py ``public_fields`` strips only the keys and
  the listing's, so a board's, a request's and a +1's views in default show them. A board's and a request's source
  key name no person. A +1's does, before an erasure: its ``sk`` is the email-derived support id
  (``SUP#{sha256(request, email)}``); the erasure by email's re-key rewrites it to the new key
  (jobs/retention/boards_rekey.py ``_copy_marker``: ``migrated_from.sk`` the new id, its ``pk`` and ``migrated_at``
  kept), so no attribute of the re-keyed +1 names the old id (D5).
- **A +1 erased between M2 and M3 counts once in default: the shared key** (no timing rule, no
  skip). One erasure job walks the deployment and every workspace, and re-keys each place's +1 of a request to ONE id
  (shared/feature_requests_store.py ``erased_support_id``: ``sup_`` + 16 hex of HMAC-SHA256 keyed by the job's own
  secret, over the request's id and the +1's old id; nothing of the person, and nothing anyone can rebuild from a
  request id, a job id or a time without the secret, which stays on the job's row: jobs/retention/boards.py
  ``erasure_key_id``). Default's copy keeps the deployment's sort key, so its old id is the same, and keeps its
  markers, pointing at the deployment's new key: M3's delta finds the deployment's re-keyed +1 at the very key of the
  migration's own copy (migration_copy.py ``_ours``) and puts it again over it (``recopied``; in M2 ``changed``),
  never as a new row: the double count is CLOSED. delta-gone reads that copy as any other (its source, the
  deployment's new key, is there). The +1's tombstone is keyed by its place (jobs/retention/boards.py ``tombstone``: a
  workspace's ``{ws}#{id}``), since both places' +1s now share the id; one job's tries share it too, so a page read
  again before a +1's re-key leaves one tombstone. Two +1s of one person on one request (an old random id beside an
  address-derived one) have two old ids, so two new ones.
- **Named, not fixed: an erasure restarted under a new job** (closed by a planned stable erasure id,
  which must carry the job's secret across the restart, and which only ``erasure_key_id`` will read). An erasure
  started again after a partial failure (``SupportKeptChanging``, or any stop its row says to start it again after)
  is a new job, with a new secret (api/settings_handler.py ``_new_erasure_job``, jobs/retention/runs.py
  ``claim_erasure_job``). If the first job re-keyed the deployment's +1 and the second re-keys default's copy, the two
  keys differ: the delta copies the deployment's +1 under the first key, and delta-gone then finds default's other
  copy pointing at a source the deployment does not hold, a ``feedback_boards`` copy, which no policy places
  (``GONE_UNPLACED``): M3 refuses ``delta_gone_unplaced`` by name and deletes nothing, so no double count passes the
  cut-over silently. The operator's way out is the runbook's (docs/multi-workspace.md, M3). The same holds for the
  other case of two jobs: a job naming default alone needs default ``active`` (shared/erasure_scope.py
  ``whole_source_in``: a context resolves only for an active workspace), so only after an M4 rollback and a rerun of
  M3; if it re-keyed default's copy and the deployment's job then re-keys the deployment's +1 (default's, already
  without the address, is not re-keyed again), the keys differ in the same way and M3 refuses in the same way.
- **Not reached, said:** a ``list`` board's audience may list addresses (``audience.emails``), which the erasure by
  email reaches in neither scope (jobs/retention/boards.py reads the requests and +1s only): the copy makes a second
  one, in default's board, which default's hard delete sweeps.
"""
from __future__ import annotations

# jscpd:ignore-start — the header every M2 rules module opens with (migration_board.py's): the path to shared.* and
# the engine, as migration_copy.py puts them.
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'lambda'))  # shared.*, as migration_copy.py puts it

import migration_copy as copier

from shared.exceptions import ValidationError
from shared.feature_boards_audience import derived_row
from shared.feature_boards_store import (
    SEEDED_MARKER_KEY,
    board_key,
    boards_partition,
    is_board_id,
    is_slug,
    seeded_marker_key,
    slug_key,
)
from shared.feature_requests_store import ENRICHMENT_VERSION_SK_PREFIX, request_key, request_pk, requests_partition
from shared.ws_repo import WorkspaceScope

# jscpd:ignore-end of the header

FAMILY: Final = 'feedback_boards'
TABLE: Final = 'voc-feature-requests'
BOARD_HEAD: Final = 'BOARD#'
SLUG_HEAD: Final = 'SLUG#'
REQUEST_HEAD: Final = 'FR#'
META_SK: Final = 'META'
#: A slug guard's sort key (shared/feature_boards_store.py ``slug_key``).
SLUG_SK: Final = 'BOARD'
SUPPORT_SK_PREFIX: Final = 'SUP#'
#: The one index the stores set, on a board's and a request's ``META`` only (shared/indexes.py's listing, gsi1).
LISTING_INDEX: Final = ('gsi1pk', 'gsi1sk')
UNKNOWN_BOARD_ROW: Final = 'unknown_board_row'
INDEX_NOT_PLACED: Final = 'index_not_placed'
NOT_ITS_LISTING: Final = 'not_its_listing'
ID_MISMATCH: Final = 'board_row_id_mismatch'
ORPHAN_REQUEST_ROWS: Final = 'orphan_request_rows'
ORPHAN_SLUG_GUARD: Final = 'orphan_slug_guard'
AUDIENCE_UNBUILT: Final = 'board_audience_unbuilt'
#: ``rebuild_audience``'s outcomes, in the step's report as ``board_audience``.
REBUILT: Final = 'rebuilt'
UNCHANGED: Final = 'unchanged'
NO_BOARDS: Final = 'no_boards'
#: The derived row's own fields (``derived_row``), what a rerun compares (its ``updated_at`` aside).
AUDIENCE_FIELDS: Final = ('company', 'anyone', 'domains', 'emails')


class Refused(copier.FamilyRefused):
    """A feedback boards row the step will not copy (the family ``feedback_boards``), named in migrate_copy.py
    ``REFUSALS``."""

    of = FAMILY


def boards_item(item: dict[str, Any]) -> dict[str, Any]:
    """A copied boards row as it is; Refused for a form the family does not have (the module docstring)."""
    if any(str(name).startswith('gsi') and name not in LISTING_INDEX for name in item):
        raise Refused(INDEX_NOT_PLACED)
    source = item[copier.MIGRATED_FROM]
    scope = WorkspaceScope(str(item['pk']).split('#', 2)[1])
    listing, key = _placed(str(source['pk']), str(source['sk']), item, scope)
    if listing is None:
        if any(name in item for name in LISTING_INDEX):
            raise Refused(INDEX_NOT_PLACED)
    elif item.get('gsi1pk') != listing or not isinstance(item.get('gsi1sk'), str) or not item['gsi1sk']:
        raise Refused(NOT_ITS_LISTING)
    if {'pk': item['pk'], 'sk': item['sk']} != key:
        raise Refused(UNKNOWN_BOARD_ROW)  # never a key default's stores would not build
    return item


def _placed(pk: str, sk: str, item: Mapping[str, Any],
            scope: WorkspaceScope) -> tuple[str | None, dict[str, str]]:
    """The row's listing partition in default (None: the stores list it nowhere) and the key default's stores give
    it; Refused for a form they never write."""
    if pk == SEEDED_MARKER_KEY['pk']:
        if sk != SEEDED_MARKER_KEY['sk']:
            raise Refused(UNKNOWN_BOARD_ROW)
        return None, seeded_marker_key(workspace=scope)
    if pk.startswith(BOARD_HEAD):
        board_id = pk.removeprefix(BOARD_HEAD)
        if sk != META_SK or not is_board_id(board_id) or not is_slug(item.get('slug')):
            raise Refused(UNKNOWN_BOARD_ROW)
        _same_id(item, 'board_id', board_id, required=True)
        return boards_partition(workspace=scope), board_key(board_id, workspace=scope)
    if pk.startswith(SLUG_HEAD):
        slug = pk.removeprefix(SLUG_HEAD)
        if sk != SLUG_SK or not is_slug(slug) or not is_board_id(item.get('board_id')):
            raise Refused(UNKNOWN_BOARD_ROW)
        return None, slug_key(slug, workspace=scope)
    if pk.startswith(REQUEST_HEAD):
        return _request_row(pk.removeprefix(REQUEST_HEAD), sk, item, scope)
    raise Refused(UNKNOWN_BOARD_ROW)


def _request_row(request_id: str, sk: str, item: Mapping[str, Any],
                 scope: WorkspaceScope) -> tuple[str | None, dict[str, str]]:
    """A request partition's row: its ``META`` (listed), a +1 or a kept enrichment (unlisted, in the partition)."""
    if not request_id or '#' in request_id:
        raise Refused(UNKNOWN_BOARD_ROW)
    if sk == META_SK:
        _same_id(item, 'request_id', request_id, required=True)
        return requests_partition(workspace=scope), request_key(request_id, workspace=scope)
    support = sk.removeprefix(SUPPORT_SK_PREFIX) if sk.startswith(SUPPORT_SK_PREFIX) else None
    if support is not None and support and '#' not in support:
        _same_id(item, 'request_id', request_id)
        _same_id(item, 'support_id', support)
    elif not (sk.startswith(ENRICHMENT_VERSION_SK_PREFIX) and sk.removeprefix(ENRICHMENT_VERSION_SK_PREFIX)):
        raise Refused(UNKNOWN_BOARD_ROW)
    return None, {'pk': request_pk(request_id, workspace=scope), 'sk': sk}


def _same_id(item: Mapping[str, Any], name: str, expected: str, *, required: bool = False) -> None:
    """Refused (``board_row_id_mismatch``) when the row's ``name`` is not its key's id (absent: only if ``required``:
    a +1 from before boards may carry neither id, the stores read them from its key)."""
    if (name in item or required) and item.get(name) != expected:
        raise Refused(ID_MISMATCH)


def rows_reachable(read_source: Callable[[Mapping[str, str]], Mapping[str, Any] | None],
                   by_family: Mapping[str, Sequence[Mapping[str, Any]]]) -> None:
    """The step's page guard (after ``boards_item`` passed every row): Refused when a copy would be one default's
    hard delete and erasure never reach. A request's rows with no ``META`` (``orphan_request_rows``: no listing names
    the partition) and a slug guard whose board is not there or names another slug (``orphan_slug_guard``: the delete
    finds a guard by its board's ``slug`` alone). One strongly consistent read of the deployment's row (``read_source``)
    per request or guard whose ``META`` the page does not hold, before anything of the page is written. The refusal
    names the deployment row to remove (``row``: the request partition's first such row by sort key, or the guard)."""
    rows = by_family.get(FAMILY, ())
    on_page = {(str(row['pk']), str(row['sk'])): row for row in rows}
    beside: dict[str, str] = {}  # each request partition on the page: its first row but the META, by sort key
    for pk, sk in sorted(on_page):
        if pk.startswith(REQUEST_HEAD) and sk != META_SK:
            beside.setdefault(pk, sk)
    for pk, sk in beside.items():
        meta = request_key(pk.removeprefix(REQUEST_HEAD))
        if (pk, META_SK) not in on_page and read_source(meta) is None:
            raise Refused(ORPHAN_REQUEST_ROWS, row={'pk': pk, 'sk': sk})
    for row in rows:
        pk = str(row['pk'])
        if not pk.startswith(SLUG_HEAD):
            continue
        key = board_key(str(row.get('board_id')))
        board = on_page.get((key['pk'], key['sk'])) or read_source(key)
        if board is None or board.get('slug') != pk.removeprefix(SLUG_HEAD):
            raise Refused(ORPHAN_SLUG_GUARD, row={'pk': pk, 'sk': str(row['sk'])})


def listed_board_ids(boards: Sequence[Mapping[str, Any]]) -> list[str]:
    """The ids of the deployment's boards as its own listing gives them (``list_boards`` in the deployment's scope:
    the listing every board write of the deployment has long settled; only the ids are taken from it)."""
    return [str(board['board_id']) for board in boards if is_board_id(board.get('board_id'))]


def audience_row(boards: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """``derived_row`` over ``boards`` (the non-archived ones' union); Refused (``board_audience_unbuilt``) past the
    row's bounds."""
    try:
        return derived_row(boards)
    except ValidationError as error:
        raise Refused(AUDIENCE_UNBUILT) from error


def buildable(ids: Sequence[str], read_base: Callable[[str], Mapping[str, Any] | None]) -> None:
    """The dry run's check, after its walk: the row ``--apply`` would build, over the deployment's own boards read by
    key (``read_base``: each listed id's ``META``, strongly consistent; one gone since its listing left out), so a
    union past the row's bounds refuses (``board_audience_unbuilt``) before anything is written, as ``--apply``
    would after its walk."""
    audience_row([board for board in (read_base(board_id) for board_id in ids) if board is not None])


def rebuild_audience(ids: Sequence[str], read_copy: Callable[[str], Mapping[str, Any] | None],
                     there: Mapping[str, Any] | None,
                     write: Callable[[Mapping[str, Any]], None]) -> tuple[str, list[str]]:
    """Default's board audience over the deployment's listed board ``ids``, each one's COPY in default read by key
    (``read_copy``: ``board_key(id, workspace=d)``, strongly consistent, never default's listing index, which may still
    hold a board's older version after M3's delta put it again), the non-archived ones' union (``derived_row``),
    written by ``write`` unless ``there`` (the row default holds) already says the same: ``rebuilt``, ``unchanged``,
    or ``no_boards`` (no listed board: nothing written), with the listed boards that have no copy in default yet, left
    out of the row (only narrower for it; the report's ``boards_without_copy``). Refused before any write: a union past
    the row's bounds (``board_audience_unbuilt``)."""
    if not ids:
        return NO_BOARDS, []
    boards: list[Mapping[str, Any]] = []
    missing: list[str] = []
    for board_id in ids:
        copy = read_copy(board_id)
        if copy is None:
            missing.append(board_id)
        else:
            boards.append(copy)
    row = audience_row(boards)
    if there is not None and {name: there.get(name) for name in AUDIENCE_FIELDS} == row:
        return UNCHANGED, missing
    write(row)
    return REBUILT, missing
