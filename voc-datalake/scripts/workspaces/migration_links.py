"""3h-M2, the voc-projects wave, P3 (docs/multi-workspace.md, the row families' "Review links"): the rules of the
``docshares`` copy step that the generic engine (migration_copy.py) does not hold. The step is
scripts/workspaces/migrate_copy.py's; this module holds the decisions, every store injected.

- **Registered before the link** (``register_links``): default's hard delete reaches a review link only through its
  workspace's registry, ``WS#{d}#DOCSHARE_IDS`` / ``{id}`` (jobs/workspace_delete/sweeps.py ``_review_link_pages``),
  and a workspace's per-project delete through the same rows' ``project_id``. So before a page's links are copied,
  each one's registry row is put in default first, copied from the deployment's own registry (``DOCSHARE_IDS`` /
  ``{id}``, read whole under each page's lock): the same row the Scan copies when it reaches the registry (a
  deployment's and a workspace's registry rows hold the same fields, shared/document_share.py ``_deployment_rows``,
  ``_workspace_rows``), so the Scan counts it ``already`` then.
- **Nothing unregistered is copied** (``check_row``): a link row whose id the registry does not hold refuses
  (``unregistered_link``); an id not shaped like a link id refuses (``malformed_id``: the delete drops such a
  registry row and reaches nothing); a registry row of a project the project registry never held refuses
  (``orphan_review_link``: default's per-project delete could not reach it); a link of a project the deployment
  deleted refuses (``deleted_project_link``: its META a tombstone, or gone; the registry keeps a deleted project's
  id, and such a link, with its secret id and its reviewers' addresses, is never copied where M3 would route it:
  scripts/projects/sweep_deleted_project_reviews.py removes these links, a checked precondition); a row of a link's
  partition other than its ``META``, or a link row naming another project or series than its registry row, refuses
  (``unknown_link_row``: default's delete removes ``META`` alone); any listing index (``gsi1pk``) refuses
  (``unknown_listing_index``: no row of the family carries one).
- **Not this step's:** the backfill's rows in the same registry (its marker ``MIGRATION#review-registries`` and its
  progress while it runs: ``MIGRATION#…``, a kept form of their own), and a workspace's routing rows (``DOCSHARE#{id}`` naming a workspace: the workspace's, by their owner
  attribute). Routing a link to default is M3's (``route_share_id`` at the mark): until then the deployment's own
  link row keeps serving its reviewers, and default's copy is reached by nothing but its delete.
"""
from __future__ import annotations

import sys
from collections.abc import Callable, Iterable, Mapping
from collections.abc import Set as AbstractSet
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'lambda'))  # shared.*, as migration_copy.py puts it

import migration_copy as copier

from shared.project_keys import DEPLOYMENT_LINK_REGISTRY_PK
from shared.review_share_audience import SHARE_PK_PREFIX, SHARE_SK, is_share_id

FAMILY: Final = 'docshares'
LINK_REGISTRY_PK: Final = DEPLOYMENT_LINK_REGISTRY_PK
#: The sort keys of the link registry that are the backfill's own (its marker, its progress while it runs), the
#: kept form ``review_registries_marker`` (migration_families.py): never a link.
BACKFILL_SK_PREFIX: Final = 'MIGRATION#'
UNREGISTERED_LINK: Final = 'unregistered_link'
MALFORMED_ID: Final = 'malformed_id'
ORPHAN_REVIEW_LINK: Final = 'orphan_review_link'
#: A link of a project deleted in the deployment (its META a tombstone, or gone): never copied into default, where
#: M3 would route its id; scripts/projects/sweep_deleted_project_reviews.py removes such links first.
DELETED_PROJECT_LINK: Final = 'deleted_project_link'
#: A row of a link's partition that is not its ``META`` (default's delete removes ``META`` alone), or a link row
#: whose project or series is not its registry row's.
UNKNOWN_LINK_ROW: Final = 'unknown_link_row'
UNKNOWN_LISTING_INDEX: Final = 'unknown_listing_index'
REGISTRY_DIFFERS: Final = 'registry_differs'


class Refused(copier.ItemRefused):
    """A row the docshares step will not copy: the engine's ItemRefused for the family, with its ``reason``."""

    def __init__(self, reason: str) -> None:
        super().__init__(FAMILY, reason)


def registry(rows: Iterable[Mapping[str, Any]]) -> dict[str, Mapping[str, Any]]:
    """The deployment's link registry as one page reads it, by link id, the backfill's own rows left out (its marker,
    its progress: ``BACKFILL_SK_PREFIX``). Refused (``malformed_id``) for an id not shaped like a link id."""
    found: dict[str, Mapping[str, Any]] = {}
    for row in rows:
        share_id = str(row.get('sk', ''))
        if share_id.startswith(BACKFILL_SK_PREFIX):
            continue
        if not is_share_id(share_id):
            raise Refused(MALFORMED_ID)
        found[share_id] = row
    return found


def link_of(item: Mapping[str, Any]) -> str:
    """The link id a source row of the family names: its registry row's sort key, or its link row's partition."""
    pk, sk = str(item.get('pk', '')), str(item.get('sk', ''))
    return sk if pk == LINK_REGISTRY_PK else pk.removeprefix(SHARE_PK_PREFIX)


@dataclass(frozen=True)
class LinkState:
    """What one page judges its links by: the deployment's link registry by id, its project registry's ids, and of
    those the projects deleted in the deployment (their META a tombstone, or gone)."""

    links: Mapping[str, Mapping[str, Any]]
    projects: AbstractSet[str]
    deleted: AbstractSet[str]


def check_row(item: Mapping[str, Any], state: LinkState) -> None:
    """Every rule a source row of the family must pass before anything of its page is written: no listing index; a
    link row is its link's ``META`` and names its registry row's project and series; a link id shaped like one, held by
    the registry, of a project the project registry holds and the deployment did not delete."""
    if item.get('gsi1pk') is not None:
        raise Refused(UNKNOWN_LISTING_INDEX)
    share_id = link_of(item)
    if not is_share_id(share_id):
        raise Refused(MALFORMED_ID)
    if share_id not in state.links:
        raise Refused(UNREGISTERED_LINK)
    registered = state.links[share_id]
    if str(item.get('pk', '')) != LINK_REGISTRY_PK and (
            item.get('sk') != SHARE_SK or any(item.get(name) != registered.get(name)
                                              for name in ('project_id', 'series_id'))):
        raise Refused(UNKNOWN_LINK_ROW)
    project = registered.get('project_id')
    if project not in state.projects:
        raise Refused(ORPHAN_REVIEW_LINK)
    if project in state.deleted:
        raise Refused(DELETED_PROJECT_LINK)


def linked_projects(items: Iterable[Mapping[str, Any]], links: Mapping[str, Mapping[str, Any]]) -> list[str]:
    """The project ids a page's rows name through their links' registry rows (``check_row`` judges a row by its own
    link's project alone), each once, sorted (the reads' order only); a row whose link the registry does not hold
    names none (``check_row`` refuses it as unregistered)."""
    named = ((links.get(link_of(item)) or {}).get('project_id') for item in items)
    return sorted({str(project) for project in named if project})


@dataclass(frozen=True)
class Registered:
    """What one page registered: the registry rows put new, and the ones already there."""

    put: int = 0
    already: int = 0


def register_links(items: Iterable[Mapping[str, Any]], links: Mapping[str, Mapping[str, Any]],
                   copy_of: Callable[[Mapping[str, Any]], Mapping[str, Any]],
                   put_new: Callable[[Mapping[str, Any]], bool],
                   existing: Callable[[Mapping[str, Any]], Mapping[str, Any] | None],
                   same: Callable[[Mapping[str, Any], Mapping[str, Any]], bool]) -> Registered:
    """Before a page's rows are copied, each link's registry row in default (``copy_of`` makes it as the Scan does),
    put only if absent, once per page. Refused (``registry_differs``) when its key holds another row."""
    put = already = 0
    for share_id in sorted({link_of(item) for item in items}):
        copy = copy_of(links[share_id])
        if put_new(copy):
            put += 1
            continue
        there = existing(copy)
        if there is None or not same(there, copy):
            raise Refused(REGISTRY_DIFFERS)
        already += 1
    return Registered(put, already)
