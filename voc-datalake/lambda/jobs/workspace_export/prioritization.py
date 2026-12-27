"""A workspace's prioritization board in its export (8.00.00, docs/multi-workspace.md "Export and delete";
docs/prioritization.md "Storage").

* ``prioritization``: the board's one partition in voc-aggregates, ``WS#{ws}#PRIORITIZATION``
  (shared/prioritization_keys.py; the partition the workspace's hard delete sweeps, jobs/workspace_delete/sweeps.py
  ``board``), a page at a time, each row by its kind (its ``sk``) with only the fields that kind lists:

  - the scoring setup, ``CONFIG`` (``CONFIG_FIELDS``): its metrics, version and when it was saved; its editor by member
    id (``updated_by_sub``), never by the label every reader sees (``updated_by``), as the plans' approver goes out;
  - a row, ``ROW#{row}`` (``ROW_FIELDS``): which project and documents it holds, whether a ballot froze it, and its
    "Keep both versions" acknowledgement (who, by member id); never its write counter (``ballot_writes``, a fence);
  - a ballot, ``BALLOT#{row}#{kind}:{subject}`` (``ballot_shown``): its row, its reviewer, its note, its time, the
    room's display name a voter typed, and each score under the board's metric ids (the setup's every id, archived
    ones too, and the built-in four: a ballot stores each metric as a number named by its id). A signed-in reviewer's
    ballot names them by member id (``user:{sub}``, as the members entity carries the members); a room vote's is
    ``anon``, without its ballot id (the phone's handle to correct it) or its session id (the QR's secret), and no
    ballot carries its key, which spells those ids;
  - the pre-ballot scores map, ``SCORES`` (``LEGACY_FIELDS``), when one is left.

  A row of any other kind is skipped and counted (``SKIPPED``). The room votes' sessions and the rows' open-vote
  pointers (``WS#{ws}#VOTING_SESSION``, ``#VOTING_SESSION_ROW``) are not exported: each expires with its session and its
  id is the QR's secret; the ballots they took are here (entities.py ``NOT_EXPORTED``).

Since 8.01.00 (G164) the board's ballots have a partition of their own, ``WS#{ws}#PRIORITIZATION_BALLOTS``
(shared/prioritization_ballots.py), and the ones written before stay in the board's partition until
scripts/projects/move_ballots.py moves them and writes the scope's done marker. The entity reads the board's partition,
then the ballots' own (the cursor's ``ballots``), each ballot once: while the marker is missing, a ballot of the board's
partition that has a copy in the ballots' own is left to that copy, which goes out with the old one's fields under its
own (``merged_ballot``, one strongly consistent GetItem per ballot each side, only until the move is done); once the
marker exists, only the ballots' own partition's ballots go out. The marker itself is never a row of the export. An
export that runs while the move runs may list a ballot moved between its two reads twice, never none.

The cursor is the Query's key (``start``), checked by the workspace layer before it is sent, and the partition it is in
(``ballots``); the setup's metric ids are read again (one GetItem, strongly consistent) for each page, so a page resumed
after a setup change still keeps every score its ballots hold under a metric id.
"""
from __future__ import annotations

from collections.abc import Mapping
from decimal import Decimal
from typing import Any, Final

from jobs.workspace_export.pages import Page, classified_rows, items, last_key, only, start
from shared.prioritization_axes import BUILTIN_AXIS_IDS, CONFIG_SK, EDITOR_SUB_FIELD, all_axis_ids, config_from_item
from shared.prioritization_ballots import ballots_pk, is_ballot, is_moved_marker, merged_ballot, moved_key
from shared.prioritization_keys import (
    PRIORITIZATION_PK,
    ROW_BALLOT_WRITES_FIELD,
    ROW_FROZEN_AT_FIELD,
    ROW_SK_PREFIX,
    parse_ballot_sk,
)
from shared.row_lineage_ack import LINEAGE_ACK_FIELD
from shared.ws_repo import WorkspaceScope, WorkspaceTable

__all__ = ['ANON_REVIEWER', 'BALLOTS_PART', 'ENTITIES', 'LEFT_OUT', 'SKIPPED', 'PrioritizationSource', 'ballot_shown',
           'board_pk']

ENTITIES: Final = ('prioritization',)
#: (8.01.00, G164) The cursor's flag: True while the entity reads the ballots' own partition.
BALLOTS_PART: Final = 'ballots'
#: The board's rows of a kind this release does not list: skipped, counted.
SKIPPED: Final = 'prioritization_rows_skipped'
#: The pre-ballot scores map's ``sk`` (api/projects_handler.py ``LEGACY_SCORES_SK``, a bundle the export cannot import).
LEGACY_SCORES_SK: Final = 'SCORES'
#: A room vote's reviewer as exported: its kind only (``anon:{ballot id}`` stored).
ANON_REVIEWER: Final = 'anon'
#: The reviewer kind of a signed-in reviewer's ballot (``user:{sub}``, exported as stored).
_USER_KIND: Final = 'user:'
CONFIG_FIELDS: Final = ('pk', 'sk', 'axes', 'config_version', 'updated_at', EDITOR_SUB_FIELD)
ROW_FIELDS: Final = ('pk', 'sk', 'row_id', 'project_id', 'document_ids', 'prototype_id', 'is_default', 'created_at',
                     'updated_at', ROW_FROZEN_AT_FIELD, LINEAGE_ACK_FIELD)
#: A ballot's own fields beside its scores (the scores are named by the board's metric ids).
BALLOT_FIELDS: Final = ('row_id', 'reviewer', 'updated_at', 'notes', 'display_name')
LEGACY_FIELDS: Final = ('pk', 'sk', 'scores')
#: What the board's writers set that the export leaves out, by row kind, each decided (the module doc).
LEFT_OUT: Final[Mapping[str, frozenset[str]]] = {
    'CONFIG': frozenset({'updated_by'}),
    'ROW': frozenset({ROW_BALLOT_WRITES_FIELD}),
    'BALLOT': frozenset({'pk', 'sk', 'voting_session'}),
}


def board_pk(scope: WorkspaceScope) -> str:
    """``WS#{ws}#PRIORITIZATION``: the workspace's board (api/projects_handler.py ``_board_pk``, the layer's key)."""
    return scope.key(PRIORITIZATION_PK)


def _is_score(value: object) -> bool:
    return isinstance(value, int | Decimal | float) and not isinstance(value, bool)


def ballot_shown(item: Mapping[str, Any], metric_ids: frozenset[str]) -> dict[str, Any]:
    """A ballot as the export writes it: ``BALLOT_FIELDS``, a room vote's reviewer as ``ANON_REVIEWER``, and each score
    whose name is one of ``metric_ids``; never its key or session."""
    shown = only(item, BALLOT_FIELDS)
    reviewer = shown.get('reviewer')
    if not (isinstance(reviewer, str) and reviewer.startswith(_USER_KIND)):
        shown['reviewer'] = ANON_REVIEWER
    shown.update({name: item[name] for name in sorted(metric_ids & set(item)) if _is_score(item[name])})
    return shown


class PrioritizationSource:
    """One workspace's board, through its view of voc-aggregates."""

    def __init__(self, scope: WorkspaceScope, aggregates: WorkspaceTable) -> None:
        self.scope = scope
        self._aggregates = aggregates

    def _metric_ids(self) -> frozenset[str]:
        """Every metric id of the board's setup (archived ones too: a metric is never removed) and the built-in four."""
        stored = self._aggregates.get_item({'pk': board_pk(self.scope), 'sk': CONFIG_SK}, ConsistentRead=True)
        return frozenset(all_axis_ids(config_from_item(stored.get('Item'))['axes'])) | frozenset(BUILTIN_AXIS_IDS)

    def _shown(self, item: Mapping[str, Any], metric_ids: frozenset[str]) -> dict[str, Any] | None:
        """``item`` as its kind exports it, or None for a kind not listed."""
        sort_key = str(item.get('sk') or '')
        if sort_key == CONFIG_SK:
            return only(item, CONFIG_FIELDS)
        if sort_key == LEGACY_SCORES_SK:
            return only(item, LEGACY_FIELDS)
        if sort_key.startswith(ROW_SK_PREFIX):
            return only(item, ROW_FIELDS)
        if parse_ballot_sk(sort_key) is not None:
            return ballot_shown(item, metric_ids)
        return None

    def _moved(self) -> bool:
        """Whether the workspace's ballots are all in their own partition (its done marker, read strongly)."""
        marker = self._aggregates.get_item(moved_key(self.scope), ConsistentRead=True, ProjectionExpression='pk')
        return isinstance(marker.get('Item'), Mapping)

    def _stored(self, pk: str, sk: str) -> dict[str, Any] | None:
        found = self._aggregates.get_item({'pk': pk, 'sk': sk}, ConsistentRead=True).get('Item')
        return dict(found) if isinstance(found, Mapping) else None

    def _board_items(self, found: list[dict[str, Any]], moved: bool) -> list[dict[str, Any]]:
        """A page of the board's partition as it goes out: a ballot left out once the move is done, or while it has a
        copy in the ballots' own partition (it goes out there, merged)."""
        kept: list[dict[str, Any]] = []
        for item in found:
            if is_ballot(item) and (moved or self._stored(ballots_pk(self.scope), str(item['sk'])) is not None):
                continue
            kept.append(item)
        return kept

    def _ballot_items(self, found: list[dict[str, Any]], moved: bool) -> list[dict[str, Any]]:
        """A page of the ballots' own partition as it goes out: its marker left out; each ballot over its copy left in
        the board's partition while the move is not done (``merged_ballot``)."""
        kept: list[dict[str, Any]] = []
        for item in found:
            if is_moved_marker(item):
                continue
            if not moved and is_ballot(item):
                item = merged_ballot(self._stored(board_pk(self.scope), str(item['sk'])), item) or item
            kept.append(item)
        return kept

    def page(self, _entity: str, cursor: Mapping[str, Any]) -> Page:
        """One page of the board (its partition, then its ballots' own), each skipped row counted once (pages.py
        ``classified_rows``)."""
        in_ballots = cursor.get(BALLOTS_PART) is True
        here: dict[str, Any] = {BALLOTS_PART: True} if in_ballots else {}
        pk = ballots_pk(self.scope) if in_ballots else board_pk(self.scope)
        page = self._aggregates.query('pk', pk, **start(cursor.get('start')))
        moved = self._moved()
        found = self._ballot_items(items(page), moved) if in_ballots else self._board_items(items(page), moved)
        metric_ids = self._metric_ids()
        rows, skipped = classified_rows({'Items': found}, lambda item: self._shown(item, metric_ids), here, SKIPPED)
        following = last_key(page)
        if following:
            after: dict[str, Any] | None = {**here, 'start': following}
        else:
            after = None if in_ballots else {BALLOTS_PART: True}
        return Page(rows, after, {SKIPPED: skipped} if skipped else {})
