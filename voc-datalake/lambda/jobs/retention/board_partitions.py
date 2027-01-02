"""voc-retention: the two partitions a board's ballot walk reads while the ballots move (8.00.00, G164;
shared/prioritization_ballots.py, docs/prioritization.md "Storage").

Since 8.00.00 a board's ballots are written to their own partition (``PRIORITIZATION_BALLOTS``, a workspace's
``WS#{ws}#PRIORITIZATION_BALLOTS``), and the ones written before stay in the board's (``PRIORITIZATION``) until
scripts/projects/move_ballots.py moves them and writes the scope's done marker. A board's walk (board_ballots.py, a
signed-in person's ballots and the rows' and setup's labels; room_ballots.py, a room vote's ballot) is one part a
step, ``{from: key, ballots: bool}``: the board's partition first (``ballots`` false), then the ballots' own
(``ballots`` true). The signed-in walk always reads the board's partition (its rows and setup hold the labels it
clears); the room walk, which looks at ballots only, starts in the ballots' own partition once the scope's marker
exists (``start_part``). A part carried from before 8.00.00 (``{from}`` alone) is a part of the board's partition.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from shared.prioritization_ballots import moved_key
from shared.project_walk import checked_key
from shared.ws_repo import WorkspaceScope

__all__ = ['BALLOTS', 'board_part', 'next_part', 'start_part']

#: The part's flag: True while the walk reads the ballots' own partition.
BALLOTS: Final = 'ballots'


def board_part(carried: object, error: str) -> dict[str, Any]:
    """A carried board part, checked: ``{from, ballots}`` (``ballots`` False when absent); ValueError(``error``)
    otherwise."""
    if not isinstance(carried, Mapping):
        raise ValueError(error)
    in_ballots = carried.get(BALLOTS, False)
    if not isinstance(in_ballots, bool):
        raise ValueError(error)
    return {'from': checked_key(carried.get('from')), BALLOTS: in_ballots}


def start_part(view: Any, scope: WorkspaceScope | None, carried: object, error: str) -> dict[str, Any]:
    """The part a ballots-only walk reads from: ``carried`` as it is once started; a fresh one (no ``from``) in the
    ballots' own partition when the scope's done marker exists (one strongly consistent GetItem through ``view``, the
    scope's table view), else in the board's."""
    part = board_part(carried, error)
    if (isinstance(carried, Mapping) and 'from' in carried) or part[BALLOTS]:
        return part
    moved = view.get_item(moved_key(scope), ConsistentRead=True, ProjectionExpression='pk').get('Item')
    return {'from': None, BALLOTS: isinstance(moved, Mapping)}


def next_part(part: Mapping[str, Any], following: dict[str, Any] | None) -> dict[str, Any] | None:
    """The walk's next part after one page: the same partition from ``following``; the ballots' own partition's start
    once the board's is read; None once the ballots' own is read too."""
    if following is not None:
        return {'from': following, BALLOTS: part[BALLOTS]}
    if not part[BALLOTS]:
        return {'from': None, BALLOTS: True}
    return None
