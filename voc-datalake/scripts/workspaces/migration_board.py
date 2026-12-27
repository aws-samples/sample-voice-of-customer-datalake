"""3h-M2, the prioritization board (docs/multi-workspace.md, the row families' "Prioritization"): the rules of the
``board`` copy step that the generic engine (migration_copy.py) does not hold. The step is
scripts/workspaces/migrate_copy.py's; this module holds the decisions.

- **The rows** (voc-aggregates, the family ``board``, one partition ``PRIORITIZATION``; shared/prioritization_keys.py):
  each row ``ROW#{row}`` (a project's documents: its ``project_id`` and ``document_ids``, its freeze mark and ballot
  count), each ballot ``BALLOT#{row}#user:{sub}`` (a signed-in reviewer's) or ``#anon:{id}`` (a room's), the scoring
  setup ``CONFIG`` (``config_version``, the next edit's base, shared/prioritization_axes.py), the legacy scores
  ``SCORES`` and (8.00.00) each project's row count ``ROWCOUNT#{project}`` (shared/prioritization_row_counts.py); and
  (8.01.00, G164) the ballots' own partition ``PRIORITIZATION_BALLOTS``: each ballot written since 8.01.00 or moved
  there (scripts/projects/move_ballots.py), and the move's done marker ``MOVED``. Each moves to
  ``WS#{d}#PRIORITIZATION`` / ``WS#{d}#PRIORITIZATION_BALLOTS`` with every attribute as it is (``board_item``): the
  marker too, so default's board reads as moved exactly when the deployment's did (its old partition then holds no
  ballot to copy); run the move before or after this step, never during it. The ids stay,
  as the projects step keeps a project's; a room's ballot is copied too, so default's board scores what the
  deployment's does (its session, ``voting_session``, is a TTL row never copied, as it expires in the deployment).
  A ballot of a reviewer who will not be default's member is copied as a comment by anyone is (P1): the board is
  shared, its ballots shown to every reader.
- **Reached with no listing:** default's hard delete sweeps ``WS#{d}#PRIORITIZATION`` and its ballots' partition whole
  (jobs/workspace_delete/sweeps.py ``PARTITION_FAMILIES['board']``) and the erasure by email walks default's board
  (jobs/retention/board_ballots.py), so no row is listed.
- **Refused before any write** (``board_item``, in the dry run too): a row form the partition does not have
  (``unknown_board_row``: a row naming no project too), a ballot key that names no row or no reviewer of a kind the
  board writes (``malformed_ballot``, a row id with ``#`` too, as ``ROW#`` refuses one), an index attribute on any
  row (``index_not_placed``: a ``gsi*`` attribute, which voc-aggregates has no index for and no board writer sets,
  so such a row was not the board's; the table's one index, ``metric_type``, the engine places under default's
  prefix), and a verification fixture's row (``verification_fixture_project``, by the fixture provider's marker or
  a ``proj_vf_`` project id, as the projects step refuses that project's rows: the operator removes the fixture data
  first).
- **A row's project held by default first** (``projects_held``, the step's page guard): a row naming a project whose
  claim does not name default (``row_project_missing``) refuses the step, so it runs after the projects step.
- **Not reached, said:** a room's ballot may hold the voter's own free text ``display_name``, which the erasure by
  email reaches in neither scope (jobs/retention/board_ballots.py, TENETS.md D5's gap): the copy makes a second one
  of it, in default's board, which default's hard delete sweeps.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any, Final

import migration_copy as copier

from shared.prioritization_axes import CONFIG_SK
from shared.prioritization_keys import (
    BALLOT_SK_PREFIX,
    BALLOTS_MOVED_SK,
    PRIORITIZATION_BALLOTS_PK,
    ROW_COUNT_SK_PREFIX,
    ROW_SK_PREFIX,
    parse_ballot_sk,
)
from shared.project_writes import is_verification_fixture, is_verification_fixture_project

FAMILY: Final = 'board'
#: The legacy scores' one row (api/projects_handler.py ``LEGACY_SCORES_SK``), read when a row has no ballots.
LEGACY_SCORES_SK: Final = 'SCORES'
#: The reviewer kinds the board writes: a signed-in person's (``user:{sub}``) and a room's (``anon:{ballot id}``).
REVIEWER_KINDS: Final = ('user:', 'anon:')
UNKNOWN_BOARD_ROW: Final = 'unknown_board_row'
MALFORMED_BALLOT: Final = 'malformed_ballot'
INDEX_NOT_PLACED: Final = 'index_not_placed'
#: The projects step's reason for a fixture project's rows (migration_projects.py ``VERIFICATION_FIXTURE``).
VERIFICATION_FIXTURE: Final = 'verification_fixture_project'
ROW_PROJECT_MISSING: Final = 'row_project_missing'


class Refused(copier.FamilyRefused):
    """A board row the step will not copy (the family ``board``), named in migrate_copy.py ``REFUSALS``."""

    of = FAMILY


def board_item(item: dict[str, Any]) -> dict[str, Any]:
    """A copied board row as it is; Refused for a form the partition does not have (the module docstring)."""
    if any(str(name).startswith('gsi') for name in item):
        raise Refused(INDEX_NOT_PLACED)
    if is_verification_fixture(item) or is_verification_fixture_project(item.get('project_id')):
        raise Refused(VERIFICATION_FIXTURE)
    sk = str(item[copier.MIGRATED_FROM]['sk'])
    if str(item[copier.MIGRATED_FROM].get('pk', '')) == PRIORITIZATION_BALLOTS_PK:
        # (8.01.00, G164) The ballots' own partition holds ballots and the move's marker, nothing else.
        if sk == BALLOTS_MOVED_SK:
            return item
        if not sk.startswith(BALLOT_SK_PREFIX):
            raise Refused(UNKNOWN_BOARD_ROW)
    if sk in (CONFIG_SK, LEGACY_SCORES_SK) or sk.startswith(ROW_COUNT_SK_PREFIX):
        # (a project's row count, 8.00.00: copied as it is, beside the rows it counts)
        return item
    if sk.startswith(ROW_SK_PREFIX):
        row_id = sk.removeprefix(ROW_SK_PREFIX)
        if not row_id or '#' in row_id or not isinstance(item.get('project_id'), str) or not item['project_id']:
            raise Refused(UNKNOWN_BOARD_ROW)  # a row is a project's (api/projects_handler.py ``_row_record``)
        return item
    if sk.startswith(BALLOT_SK_PREFIX):
        parsed = parse_ballot_sk(sk)
        if (parsed is None or '#' in parsed[0] or not parsed[1].startswith(REVIEWER_KINDS)
                or parsed[1] in REVIEWER_KINDS):
            raise Refused(MALFORMED_BALLOT)
        return item
    raise Refused(UNKNOWN_BOARD_ROW)


def projects_held(claim_of: Callable[[str], str | None], ws: str,
                  by_family: Mapping[str, Sequence[Mapping[str, Any]]]) -> None:
    """Refused (``row_project_missing``) when a page's row names a project default does not hold: its claim
    (shared/ws_repo.py ``project_claim``, put with the project's registry copy by the projects step) names another
    workspace or none. One read per distinct project on the page, before anything of it is written, in the dry run
    too, so the step run before the projects' refuses, named, rather than copy rows default's board would not show."""
    projects = {str(row['project_id']) for row in by_family.get(FAMILY, ())
                if str(row.get('sk', '')).startswith(ROW_SK_PREFIX) and isinstance(row.get('project_id'), str)}
    for project in sorted(projects):
        if claim_of(project) != ws:
            raise Refused(ROW_PROJECT_MISSING)
