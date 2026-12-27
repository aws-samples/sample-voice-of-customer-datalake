"""voc-retention: an erasure by ``ballot_id`` deletes a room vote's anonymous ballots (8.01.00, G85; TENETS.md D5;
docs/prioritization.md "Storage").

A room vote (api/ballots_handler.py) stores each phone's ballot on the board as ``BALLOT#{row_id}#anon:{ballot_id}``
(voc-aggregates, the deployment's ``PRIORITIZATION``, a workspace's ``WS#{ws}#PRIORITIZATION``, and since 8.01.00
(G164) the ballots' own partition, ``PRIORITIZATION_BALLOTS`` / ``WS#{ws}#PRIORITIZATION_BALLOTS``; default's copy of a
room vote is default's own board): the axis numbers, ``notes`` and an optional ``display_name``, the voter's own free
text. No person key ties it to anyone, but the voter's device keeps the ballot id the API minted (the vote page shows
it, so the voter can ask for its erasure), and an admin starts an erasure with ``field: 'ballot_id'`` and that id
(``shared/prioritization_keys.py`` ``ROOM_BALLOT_ID_RE``: 32 hex characters, no source).

Which boards: the deployment's job its own board, then every workspace's the platform lists (workspaces.py, as the
signed-in ballots' walk, board_ballots.py); a workspace's own job its own board only. One strongly consistent page of
one board a step (``BOARD_PAGE`` rows): the board's partition, then the ballots' own; once the scope's ballots are all
moved (its done marker, read once as its walk starts), the ballots' own only (board_partitions.py). Each ballot of the id is deleted, one DeleteItem conditioned on it still
existing (counted in ``board_ballots_erased``; one gone meanwhile is left uncounted), and the team's scores then count
without it, as for a signed-in ballot. A workspace's exports are closed before its ballot goes (exports.py; its board
is in its export).

The audit trail: one record pair per job, ``AUDIT#tombstone#prioritization`` / ``room#{job}`` before the first delete
and ``room#{job}#done`` at the end (a workspace's own job's in its form), naming the job and its legal basis only:
never the ballot id, the board or the row. A job that finds no ballot writes neither.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import datetime
from typing import Any, Final

from botocore.exceptions import ClientError

from jobs.retention import exports, workspaces
from jobs.retention.board_partitions import BALLOTS, next_part, start_part
from jobs.retention.members import STORE_MEMBERS
from jobs.retention.copies import tombstone_record
from jobs.retention.runs import MODE_ERASE, job_scope
from shared.aws import is_conditional_check_failure
from shared.ingest_tables import table_view
from shared.prioritization_ballots import ballots_pk
from shared.prioritization_keys import PRIORITIZATION_PK, ROOM_BALLOT_ID_RE, ROOM_BALLOT_KIND, parse_ballot_sk
from shared.project_walk import query_page
from shared.retention import BALLOT_FIELD, BOARD_BALLOTS_COUNTER
from shared.scoped_keys import scoped_pk
from shared.timestamps import now_iso
from shared.ws_repo import WorkspaceScope

__all__ = ['RoomBallotEraser', 'applies']

#: The tombstones' source and partition (``AUDIT#tombstone#prioritization``), as the signed-in ballots' walk's.
SOURCE: Final = 'prioritization'
#: The rows one step reads of one board.
BOARD_PAGE: Final = 100
#: The cursor's part of the deployment's own board, and its mark once walked.
_DEPLOYMENT: Final = 'deployment'
_RECORDED: Final = 'recorded'
_BAD_STATE: Final = 'The room ballots erasure was handed an unreadable cursor'


def applies(run: Mapping[str, Any]) -> bool:
    """An erasure by ``ballot_id`` (no source)."""
    return run.get('mode') == MODE_ERASE and run.get('field') == BALLOT_FIELD and not run.get('source')


class RoomBallotEraser:
    """One step at a time (``step``), from the start (no cursor) to None once every board is walked."""

    def __init__(self, run: dict[str, Any], tables: Mapping[str, Any], value: str,
                 clock: Callable[[], datetime]) -> None:
        if not ROOM_BALLOT_ID_RE.fullmatch(value.strip()):
            raise ValueError('An erasure by ballot_id names a room vote\'s ballot id')
        self._run, self._aggregates, self._clock = run, tables['aggregates'], clock
        self._workspaces = tables.get(STORE_MEMBERS)
        self._reviewer = f'{ROOM_BALLOT_KIND}:{value.strip()}'
        self._recorded = False

    def step(self, cursor: Mapping[str, Any] | None) -> dict[str, Any] | None:
        only = workspaces.named(self._run)
        if not cursor:
            here: dict[str, Any] = workspaces.start(self._run, self._clock)
            if only is None:
                here[_DEPLOYMENT] = {}
            return here
        here = dict(cursor)
        self._recorded = here.get(_RECORDED) is True
        moved = self._walk(here, only)
        return None if moved is None else {**moved, **({_RECORDED: True} if self._recorded else {})}

    def _walk(self, here: dict[str, Any], only: str | None) -> dict[str, Any] | None:
        if _DEPLOYMENT in here:
            if only is not None or not isinstance(here[_DEPLOYMENT], Mapping):
                raise ValueError(_BAD_STATE)
            moved = self._board_page(None, here[_DEPLOYMENT])
            if moved is not None:
                return {**here, _DEPLOYMENT: moved}
            rest = {name: value for name, value in here.items() if name != _DEPLOYMENT}
            return {**rest, **workspaces.listing_start(self._clock()), workspaces.DEPLOYMENT_DONE: True}
        if only is None and here.get(workspaces.DEPLOYMENT_DONE) is not True:
            raise ValueError(_BAD_STATE)
        page = workspaces.checked_page(self._run, here)
        if not page:
            if here.get('listing_done') or self._workspaces is None:
                self._finish()
                return None
            return workspaces.listing_page(self._run, self._workspaces, here, self._clock())
        return workspaces.page_step(here, page, here.get('at') or {}, self._board_page)

    def _board_page(self, scope: WorkspaceScope | None, at: Mapping[str, Any]) -> dict[str, Any] | None:
        """One strongly consistent page of the scope's board, each ballot of the id deleted: its partition, then (8.01.00,
        G164) its ballots' own, or the ballots' own only once the scope's move is done (board_partitions.py); the
        board's part for its next page, None at its end."""
        view = table_view(scope, self._aggregates)
        part = start_part(view, scope, at, _BAD_STATE)
        pk = ballots_pk(scope) if part[BALLOTS] else scoped_pk(scope, PRIORITIZATION_PK)
        items, following = query_page(view, pk, part['from'] or None, ConsistentRead=True, Limit=BOARD_PAGE)
        for item in items:
            parsed = parse_ballot_sk(str(item.get('sk') or ''))
            if parsed is not None and parsed[1] == self._reviewer and self._delete(scope, item):
                workspaces.count(self._run, BOARD_BALLOTS_COUNTER)
        return next_part(part, following)

    def _delete(self, scope: WorkspaceScope | None, item: Mapping[str, Any]) -> bool:
        """The job's record first (once), the scope's exports closed, then one DeleteItem while the ballot exists."""
        self._started()
        if scope is not None:
            exports.note_workspace(self._run, scope, self._aggregates)
        try:
            table_view(scope, self._aggregates).delete_item({'pk': str(item['pk']), 'sk': str(item['sk'])},
                                                            ConditionExpression='attribute_exists(sk)')
        except ClientError as error:
            if not is_conditional_check_failure(error):
                raise
            return False
        return True

    def _started(self) -> None:
        if not self._recorded:
            self._record('start')
            self._recorded = True

    def _finish(self) -> None:
        if self._recorded:
            self._record('done')

    def _record(self, stage: str) -> None:
        """The job's record (``room#{job}``, or its outcome ``…#done``), put only if new: the job only."""
        job = self._run.get('job_id') or self._run['run_id']
        ref = f'room#{job}' if stage == 'start' else f'room#{job}#done'
        item = tombstone_record(self._run, SOURCE, ref, SOURCE, now_iso(), job_scope(self._run),
                                action='erasing' if stage == 'start' else 'erased')
        try:
            self._aggregates.put_item(Item={**item, 'kind': 'room_ballots'},
                                      ConditionExpression='attribute_not_exists(pk)')
        except ClientError as error:
            if not is_conditional_check_failure(error):
                raise
