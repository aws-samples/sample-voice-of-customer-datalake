"""The Prioritization partition of voc-aggregates, declared once for its two writers.

``projects_handler`` (rows, signed-in ballots, the page read) and ``ballots_handler``
(anonymous room ballots) are separate Lambda bundles that cannot import each other, but
both ship ``lambda/shared``. Each used to spell these keys itself, pinned in lockstep by a
test; they import them from here instead.

    pk = PRIORITIZATION
    sk = ROW#{row_id}                        one record per row (a project's documents)
    sk = BALLOT#{row_id}#{kind}:{subject}    a ballot written before 8.00.00 (moved out, below)
    sk = ROWCOUNT#{project_id}               how many rows the project holds (8.00.00)

    pk = PRIORITIZATION_BALLOTS              (8.00.00, G164) the board's ballots, a partition of their own
    sk = BALLOT#{row_id}#{kind}:{subject}    one ballot per reviewer per row
    sk = MOVED                               the move's done marker: no ballot is left under PRIORITIZATION

A workspace's board is the same keys under its prefix (``WS#{ws}#PRIORITIZATION``, ``WS#{ws}#PRIORITIZATION_BALLOTS``,
shared/scoped_keys.py ``scoped_pk``). Until 8.00.00 the ballots shared the rows' partition, so a delete that IAM can
pin only to a partition (an erased person's ballot, a row's) reached every row and the scoring setup too. Every
ballot is written to the ballots' own partition now; the ones written before stay readable where they are until
scripts/projects/move_ballots.py copies each, verifies the copy and removes the old one (recorded, TENETS.md D5),
then writes ``MOVED``. Until that marker exists every reader and deleter reaches both partitions
(shared/prioritization_ballots.py); a ballot in both reads as the old one with the new one's fields over it, which is
what an in-place partial save would have stored. A row and its ballots still go together: the row delete's one
transaction names both partitions.
"""
from typing import Final

from shared.row_ids import HEX32_RE

PRIORITIZATION_PK: Final = 'PRIORITIZATION'
#: (8.00.00, G164) The board's ballots' own partition (a workspace's: ``WS#{ws}#PRIORITIZATION_BALLOTS``), and its done
#: marker's sort key: written by scripts/projects/move_ballots.py once no ballot is left in ``PRIORITIZATION``.
PRIORITIZATION_BALLOTS_PK: Final = 'PRIORITIZATION_BALLOTS'
BALLOTS_MOVED_SK: Final = 'MOVED'
BALLOT_SK_PREFIX: Final = 'BALLOT#'
#: A signed-in reviewer's segment of a ballot's key (``user:{sub}``).
USER_BALLOT_KIND: Final = 'user:'
#: A room vote's reviewer kind (``anon:{ballot_id}``, api/ballots_handler.py ``REVIEWER_KIND_ANON``) and its ballot id's
#: shape: 32 lowercase hex characters (``BALLOT_ID_BYTES`` 16, ``secrets.token_hex``). An erasure by ``ballot_id``
#: (8.00.00, G85; jobs/retention/room_ballots.py) takes one of that shape only.
ROOM_BALLOT_KIND: Final = 'anon'
ROOM_BALLOT_ID_RE: Final = HEX32_RE
#: The pre-axes scores row of the Prioritization partition, read back for old data only.
LEGACY_SCORES_SK: Final = 'SCORES'
ROW_SK_PREFIX: Final = 'ROW#'
# A project's row count (8.00.00, shared/prioritization_row_counts.py): ``ROWCOUNT#{project_id}`` / ``rows``. Never
# ``ROW#``-prefixed, so no row reader takes it for a row.
ROW_COUNT_SK_PREFIX: Final = 'ROWCOUNT#'
ROW_COUNT_FIELD: Final = 'rows'

# The mark a row carries once a ballot has landed on it: the freeze's race half. A
# composition change is one conditional update carrying `attribute_not_exists(first_ballot_at)`,
# so the DATABASE refuses a change racing the first ballot. Both ballot writers stamp it with
# `if_not_exists` in the ballot's own transaction, so it records the FIRST ballot. Under another
# name it would be a freeze that does not freeze: a row balloted only in a room would stay
# recomposable (#339).
ROW_FROZEN_AT_FIELD: Final = 'first_ballot_at'

# How many ballot writes a row has taken (``ADD`` in every ballot transaction). A row DELETE is
# fenced on it not having moved since the read that listed the row's ballots; under another
# name a ballot landing in that window would be orphaned by a delete that committed (#342).
ROW_BALLOT_WRITES_FIELD: Final = 'ballot_writes'

# Where the ROW's write sits in a ballot transaction (the ballot's own write first, the row's
# second). Both ballot writers read `CancellationReasons` at this index to tell a vanished row
# (its condition failed) from a write conflict: the ballot's own half carries no condition, so a
# reason reported against index 0 is not a fact about the row.
BALLOT_TRANSACT_ROW_INDEX: Final = 1


def parse_ballot_sk(sk: str) -> tuple[str, str] | None:
    """Split a ballot sort key into ``(row_id, reviewer_segment)``; None for anything that is not a ballot.

    An unrelated item in the partition (a row record, the legacy SCORES map, or a future sibling) is skipped rather
    than misread as a ballot. The ``rpartition`` is safe because neither half contains '#', an invariant the write
    path ENFORCES on both halves (api/projects_handler.py). Read by the board's read and by voc-retention's ballot
    erasure (jobs/retention/board_ballots.py).
    """
    if not sk.startswith(BALLOT_SK_PREFIX):
        return None
    row_id, _, reviewer = sk[len(BALLOT_SK_PREFIX):].rpartition('#')
    if not row_id or not reviewer:
        return None
    return row_id, reviewer
