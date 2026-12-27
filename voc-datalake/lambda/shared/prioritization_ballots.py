"""Where a board's ballots are while they move to a partition of their own (8.01.00, G164; docs/prioritization.md
"Storage", shared/prioritization_keys.py).

Since 8.01.00 both ballot writers (api/projects_handler.py, a signed-in reviewer's; api/ballots_handler.py, a room
vote's) write each ballot to the ballots' own partition, ``PRIORITIZATION_BALLOTS`` (a workspace's
``WS#{ws}#PRIORITIZATION_BALLOTS``: ``ballots_pk``), never beside the rows in ``PRIORITIZATION``. A ballot written
before stays where it is until scripts/projects/move_ballots.py copies it, reads the copy back, records the old one's
removal (``AUDIT#delete``, kind ``prioritization_ballot``) and removes it; once no ballot is left there it writes the
scope's done marker (``moved_key``, ``MOVED`` in the ballots' partition).

Until a scope's marker exists every reader and deleter reaches both partitions, and after it the ballots' own only:

- a ballot in both (a save landed in the new partition before the old one was moved: a save assigns only the fields
  it carries) reads as the old one with the new one's fields over it (``merged_ballot``), which is what the save would
  have stored in place;
- ``board_ballots`` is the one merge of a board's two reads (the page read, the export);
- ``ballots_moved`` reads the marker (one strongly consistent GetItem) for a reader that does not read the ballots'
  partition whole.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import TYPE_CHECKING, Any

from shared.prioritization_keys import BALLOTS_MOVED_SK, PRIORITIZATION_BALLOTS_PK, parse_ballot_sk
from shared.scoped_keys import scoped_pk

if TYPE_CHECKING:
    from shared.ws_repo import WorkspaceScope

__all__ = ['ballots_moved', 'ballots_pk', 'board_ballots', 'is_ballot', 'is_moved_marker', 'merged_ballot',
           'moved_key']


def ballots_pk(workspace: WorkspaceScope | None) -> str:
    """The ballots' partition of a scope: the deployment's ``PRIORITIZATION_BALLOTS``, a workspace's
    ``WS#{ws}#PRIORITIZATION_BALLOTS``."""
    return scoped_pk(workspace, PRIORITIZATION_BALLOTS_PK)


def moved_key(workspace: WorkspaceScope | None) -> dict[str, str]:
    """The key of the scope's done marker: no ballot is left in its board's partition."""
    return {'pk': ballots_pk(workspace), 'sk': BALLOTS_MOVED_SK}


def is_moved_marker(item: Mapping[str, Any]) -> bool:
    """Whether a row of the ballots' partition is its done marker (never a ballot: no ``BALLOT#`` sort key)."""
    return item.get('sk') == BALLOTS_MOVED_SK


def is_ballot(item: Mapping[str, Any]) -> bool:
    """Whether a stored row is a ballot (its sort key parses as one: shared/prioritization_keys.py)."""
    sk = item.get('sk')
    return isinstance(sk, str) and parse_ballot_sk(sk) is not None


def ballots_moved(table: Any, workspace: WorkspaceScope | None) -> bool:
    """Whether the scope's ballots are all in their own partition: its marker, read strongly consistent (a boto3
    Table). False until scripts/projects/move_ballots.py wrote it."""
    response = table.get_item(Key=moved_key(workspace), ConsistentRead=True, ProjectionExpression='pk')
    return isinstance(response.get('Item'), Mapping)


def merged_ballot(old: Mapping[str, Any] | None, new: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """One ballot as the board reads it: the new partition's copy over the old one's fields (a save assigns only the
    fields it carries, so this is what it would have stored in place), the one there is, or None for neither."""
    if new is None:
        return None if old is None else dict(old)
    if old is None:
        return dict(new)
    return {**old, **new}


def board_ballots(old_items: Iterable[Mapping[str, Any]], new_items: Iterable[Mapping[str, Any]], *,
                  moved: bool) -> list[dict[str, Any]]:
    """Every ballot of a board once, from its two partitions' rows: each ballot of the ballots' partition over the old
    copy of its sort key, and an old ballot it has no copy of, while the move is not done (``moved`` False); the
    ballots' partition's only once it is. Rows that are not ballots (a row, the setup, the marker) are left out."""
    merged: dict[str, dict[str, Any]] = {}
    if not moved:
        merged.update((str(item['sk']), dict(item)) for item in old_items if is_ballot(item))
    for item in new_items:
        if is_ballot(item):
            sk = str(item['sk'])
            merged[sk] = {**merged.get(sk, {}), **item}
    return list(merged.values())
